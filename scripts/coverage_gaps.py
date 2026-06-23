#!/usr/bin/env python3
"""
coverage_gaps.py — Anvil's critical-path coverage gap finder.

Reads a coverage report and flags **untested critical-path files** — the money/auth/validation code where an
uncovered line actually hurts. It does NOT print a global percentage, because a global % is the wrong gate
(T-040/T-041/T-043): a high overall number with the payment path half-tested is a false signal, and a global
threshold is gamed with assertion-free tests. Anvil gates on the *location* of coverage, not the amount.

Supports BOTH common report formats, auto-detected:
    * LCOV `.info`            (lcov / nyc / `flutter test --coverage` / c8 lcov output)
    * coverage JSON           (Istanbul/nyc `coverage-final.json` OR Python coverage.py `coverage json`)

IMPORTANT — what this is and isn't:
    A flagged file is a *gap*, not a verdict on test quality. Coverage proves a line RAN, never that a test
    ASSERTED anything (T-040). Use this to find critical code nothing exercises; for true confidence on the
    flagged logic, add meaningful assertions (and consider mutation testing, T-042). Generated/vendored files
    are skipped so they never produce a false "uncovered" (e.g. *.g.dart, *.freezed.dart, node_modules, .next).

Usage:
    python3 coverage_gaps.py <report> [--threshold N] [--critical-pattern P ...] [--json] [--quiet]
    python3 coverage_gaps.py --self-test          # run built-in correctness tests and exit

Arguments:
    <report>                Path to an lcov .info or a coverage JSON file.

Options:
    --threshold N           Line-coverage % a critical file must meet (default: 80).
    --critical-pattern P    Add a path substring/glob counted as critical (repeatable). Defaults cover
                            payment/stripe/billing/auth/rules/pricing/checkout/payout.
    --no-default-patterns   Use only the --critical-pattern values you pass (drop the built-in set).
    --include-generated     Do NOT skip generated/vendored files (off by default; normally leave it off).
    --json                  Emit JSON instead of the text report.
    --quiet                 Only print the summary line.
    --self-test             Verify the tool against built-in fixtures; exit non-zero on failure.

Exit codes:
    0  no critical file below the threshold (the critical paths are covered)
    1  at least one critical file is below the threshold (a real gap — fails the gate, T-043)
    2  usage / IO / parse error
    3  --self-test failed

Relay runs this as the coverage stage of the pre-merge/CI gate (`checklists/pre-merge-test-gate.md`, A-GATE-006);
Anvil owns the check, Relay owns the pipeline.
"""

import argparse
import fnmatch
import json
import os
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# --------------------------------------------------------------------------------------
# Configuration: what counts as a critical path, and what is generated/vendored noise.
# --------------------------------------------------------------------------------------

# Substrings (case-insensitive) that mark a file as on a critical path (money / auth / validation).
DEFAULT_CRITICAL_PATTERNS: List[str] = [
    "payment", "stripe", "billing", "checkout", "payout",
    "auth", "pricing", "price", "commission",
    "rules",            # firestore.rules / storage.rules / *.rules
    "money", "charge", "refund", "wallet", "ledger",
]

# Generated / vendored / build output — coverage of these is meaningless, so they must NEVER be flagged.
# Matched against the normalized POSIX path (substring for dir markers, suffix for file markers).
GENERATED_DIR_MARKERS = (
    "/node_modules/", "/.next/", "/build/", "/dist/", "/out/", "/coverage/",
    "/.dart_tool/", "/vendor/", "/.nuxt/", "/__generated__/", "/generated/",
    "/.svelte-kit/", "/.turbo/", "/ios/Pods/", "/.venv/", "/venv/",
)
GENERATED_DIR_PREFIXES = (
    "node_modules/", "build/", "dist/", "out/", "coverage/", "vendor/", "generated/",
)
GENERATED_SUFFIXES = (
    ".g.dart", ".freezed.dart", ".gr.dart", ".config.dart", ".mocks.dart",
    ".pb.dart", ".pbenum.dart", ".pbjson.dart", ".pbserver.dart",
    ".d.ts", ".min.js", ".min.css", ".generated.ts", ".generated.tsx",
)
# Filename fragments that mark generated code regardless of directory.
GENERATED_NAME_FRAGMENTS = (
    ".generated.", "generated_",
)


@dataclass
class FileCoverage:
    path: str
    lines_found: int
    lines_hit: int

    @property
    def percent(self) -> float:
        if self.lines_found == 0:
            return 100.0  # no instrumentable lines → vacuously covered, never a gap
        return 100.0 * self.lines_hit / self.lines_found


@dataclass
class Report:
    files: List[FileCoverage] = field(default_factory=list)
    fmt: str = "unknown"


# --------------------------------------------------------------------------------------
# Classification helpers
# --------------------------------------------------------------------------------------

def normalize(path: str) -> str:
    """Normalize a report path to a forward-slash relative-ish form for stable matching."""
    p = path.replace("\\", "/").strip()
    # Strip a leading "./" but keep the rest so substring markers like "/node_modules/" still match.
    while p.startswith("./"):
        p = p[2:]
    return p


def is_generated(path: str) -> bool:
    p = normalize(path)
    pl = p.lower()
    if any(marker in "/" + pl for marker in GENERATED_DIR_MARKERS):
        return True
    if any(pl.startswith(prefix) for prefix in GENERATED_DIR_PREFIXES):
        return True
    if any(pl.endswith(suffix) for suffix in GENERATED_SUFFIXES):
        return True
    name = pl.rsplit("/", 1)[-1]
    if any(frag in name for frag in GENERATED_NAME_FRAGMENTS):
        return True
    return False


def is_critical(path: str, patterns: List[str]) -> bool:
    p = normalize(path).lower()
    for pat in patterns:
        pat_l = pat.lower()
        if any(ch in pat_l for ch in "*?[]"):
            if fnmatch.fnmatch(p, pat_l) or fnmatch.fnmatch(p, "*" + pat_l + "*"):
                return True
        elif pat_l in p:
            return True
    return False


# --------------------------------------------------------------------------------------
# Parsers — LCOV and coverage JSON, auto-detected.
# --------------------------------------------------------------------------------------

def parse_lcov(text: str) -> Report:
    """
    Parse LCOV .info. Records of interest per file:
        SF:<path>        start of a file record
        DA:<line>,<hits> a line with its hit count (preferred — exact)
        LF:<n> / LH:<n>  line-found / line-hit totals (fallback)
        end_of_record
    Deduped per file path: repeated SF blocks for the same file are merged (max hits per line).
    """
    files: Dict[str, Dict[int, int]] = {}
    lf_lh: Dict[str, Tuple[int, int]] = {}
    cur: Optional[str] = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("SF:"):
            cur = normalize(line[3:])
            files.setdefault(cur, {})
        elif line.startswith("DA:") and cur is not None:
            body = line[3:]
            parts = body.split(",")
            if len(parts) >= 2:
                try:
                    ln = int(parts[0])
                    hits = int(parts[1])
                except ValueError:
                    continue
                prev = files[cur].get(ln, 0)
                files[cur][ln] = max(prev, hits)  # dedup/merge: keep the highest hit count seen
        elif line.startswith("LF:") and cur is not None:
            try:
                lf = int(line[3:])
                lf_lh[cur] = (lf, lf_lh.get(cur, (0, 0))[1])
            except ValueError:
                pass
        elif line.startswith("LH:") and cur is not None:
            try:
                lh = int(line[3:])
                lf_lh[cur] = (lf_lh.get(cur, (0, 0))[0], lh)
            except ValueError:
                pass
        elif line == "end_of_record":
            cur = None

    out: List[FileCoverage] = []
    for path, da in files.items():
        if da:  # prefer exact DA data
            found = len(da)
            hit = sum(1 for h in da.values() if h > 0)
        elif path in lf_lh:  # fall back to LF/LH totals
            found, hit = lf_lh[path]
        else:
            found, hit = 0, 0
        out.append(FileCoverage(path=path, lines_found=found, lines_hit=hit))
    return Report(files=out, fmt="lcov")


def parse_coverage_json(obj: dict) -> Report:
    """
    Parse coverage JSON in either of two common shapes:

    1. Istanbul/nyc `coverage-final.json`:
         { "<abs path>": { "path": "...", "statementMap": {...}, "s": { "0": 3, "1": 0, ... } } }
       Coverage = fraction of statement counters > 0.

    2. Python coverage.py `coverage json`:
         { "files": { "<path>": { "summary": { "num_statements": N, "covered_lines": M },
                                  "executed_lines": [...], "missing_lines": [...] } } }
    """
    out: List[FileCoverage] = []

    # Shape 2: coverage.py
    if isinstance(obj.get("files"), dict):
        for path, entry in obj["files"].items():
            summary = entry.get("summary", {}) if isinstance(entry, dict) else {}
            num = summary.get("num_statements")
            cov = summary.get("covered_lines")
            if num is None or cov is None:
                executed = entry.get("executed_lines", []) if isinstance(entry, dict) else []
                missing = entry.get("missing_lines", []) if isinstance(entry, dict) else []
                cov = len(executed)
                num = len(executed) + len(missing)
            out.append(FileCoverage(path=normalize(path),
                                    lines_found=int(num or 0), lines_hit=int(cov or 0)))
        return Report(files=out, fmt="coverage.py-json")

    # Shape 1: Istanbul/nyc — top-level keys are file paths with an "s" counter map.
    looked_istanbul = False
    for path, entry in obj.items():
        if not isinstance(entry, dict) or "s" not in entry:
            continue
        looked_istanbul = True
        counters = entry.get("s", {})
        found = len(counters)
        hit = sum(1 for v in counters.values() if isinstance(v, int) and v > 0)
        real_path = entry.get("path", path)
        out.append(FileCoverage(path=normalize(real_path), lines_found=found, lines_hit=hit))
    if looked_istanbul:
        return Report(files=out, fmt="istanbul-json")

    raise ValueError("Unrecognized coverage JSON shape (not coverage.py, not Istanbul/nyc).")


def detect_and_parse(path: Path) -> Report:
    text = path.read_text(encoding="utf-8", errors="ignore")
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"file looks like JSON but failed to parse: {e}")
        return parse_coverage_json(obj)
    # LCOV records always contain SF: lines.
    if "SF:" in text or path.suffix == ".info":
        return parse_lcov(text)
    raise ValueError("could not detect format: not JSON, and no LCOV 'SF:' records found.")


# --------------------------------------------------------------------------------------
# Core: find the critical files that are below threshold (deduped).
# --------------------------------------------------------------------------------------

@dataclass
class Gap:
    path: str
    percent: float
    lines_hit: int
    lines_found: int


def find_gaps(report: Report, threshold: float, patterns: List[str],
              skip_generated: bool) -> Tuple[List[Gap], List[FileCoverage]]:
    """Return (gaps, covered_critical). Dedups files by normalized path, merging totals."""
    # Dedup: a path may appear more than once across merged reports → sum found/hit.
    merged: Dict[str, FileCoverage] = {}
    for fc in report.files:
        key = normalize(fc.path)
        if key in merged:
            prev = merged[key]
            merged[key] = FileCoverage(path=key,
                                       lines_found=prev.lines_found + fc.lines_found,
                                       lines_hit=prev.lines_hit + fc.lines_hit)
        else:
            merged[key] = FileCoverage(path=key, lines_found=fc.lines_found, lines_hit=fc.lines_hit)

    gaps: List[Gap] = []
    covered: List[FileCoverage] = []
    for fc in merged.values():
        if skip_generated and is_generated(fc.path):
            continue  # never flag generated/vendored files — no false "uncovered"
        if not is_critical(fc.path, patterns):
            continue  # only critical paths are gated (T-043), not the whole tree
        if fc.percent + 1e-9 < threshold:
            gaps.append(Gap(path=fc.path, percent=round(fc.percent, 1),
                            lines_hit=fc.lines_hit, lines_found=fc.lines_found))
        else:
            covered.append(fc)
    gaps.sort(key=lambda g: (g.percent, g.path))
    covered.sort(key=lambda f: f.path)
    return gaps, covered


def render_text(gaps: List[Gap], covered: List[FileCoverage], threshold: float,
                fmt: str, quiet: bool) -> str:
    lines: List[str] = []
    if not quiet:
        lines.append(f"Coverage report format: {fmt}.  Critical-path threshold: {threshold:.0f}%.")
        lines.append("(No global % is reported by design — Anvil gates on critical-path location, T-041/T-043.)")
        lines.append("")
        for g in gaps:
            lines.append(f"🔴 UNCOVERED CRITICAL  {g.path}")
            lines.append(f"     {g.percent:.1f}%  ({g.lines_hit}/{g.lines_found} lines)  < {threshold:.0f}%")
        for f in covered:
            lines.append(f"✅ covered critical    {f.path}  ({f.percent:.1f}%)")
        if not gaps and not covered:
            lines.append("No critical-path files matched. Check --critical-pattern, or there are none here.")
        lines.append("")
    if gaps:
        lines.append(f"Summary: {len(gaps)} critical file(s) below {threshold:.0f}% — GATE FAILS (exit 1). "
                     f"Coverage shows a line RAN, not that a test ASSERTED (T-040).")
    else:
        crit_n = len(covered)
        lines.append(f"Summary: 0 critical files below {threshold:.0f}% across {crit_n} critical file(s) — "
                     f"gate passes (exit 0). Green ≠ correct; add meaningful assertions (T-040/T-042).")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# Self-test: proves it flags an uncovered payment file, ignores generated files, and dedups.
# --------------------------------------------------------------------------------------

def self_test() -> int:
    failures = 0

    def check(desc: str, cond: bool) -> None:
        nonlocal failures
        print(f"  {'PASS' if cond else 'FAIL'}  {desc}")
        if not cond:
            failures += 1

    # --- Fixture 1: LCOV with an uncovered payment file, a covered auth file, a generated file,
    #                and a non-critical file. ----------------------------------------------------
    lcov = "\n".join([
        "SF:functions/src/payments.ts",
        "DA:1,1", "DA:2,0", "DA:3,0", "DA:4,0", "DA:5,1",     # 2/5 hit → 40%
        "end_of_record",
        "SF:functions/src/auth/authorize.ts",
        "DA:1,1", "DA:2,1", "DA:3,1", "DA:4,1",               # 4/4 hit → 100%
        "end_of_record",
        "SF:lib/models/order.freezed.dart",                  # GENERATED — must be skipped
        "DA:1,0", "DA:2,0",
        "end_of_record",
        "SF:node_modules/stripe/index.js",                   # VENDORED + 'stripe' in path — must be skipped
        "DA:1,0",
        "end_of_record",
        "SF:src/components/Button.tsx",                      # not critical → ignored
        "DA:1,0",
        "end_of_record",
    ])
    rep = parse_lcov(lcov)
    gaps, covered = find_gaps(rep, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    gap_paths = {g.path for g in gaps}
    cov_paths = {c.path for c in covered}

    check("flags the uncovered payment file (payments.ts @ 40%)",
          "functions/src/payments.ts" in gap_paths)
    check("counts the covered auth file as covered (authorize.ts @ 100%)",
          "functions/src/auth/authorize.ts" in cov_paths)
    check("ignores the generated *.freezed.dart file (no false uncovered)",
          all("freezed.dart" not in p for p in gap_paths | cov_paths))
    check("ignores the vendored node_modules/stripe file despite 'stripe' matching",
          all("node_modules" not in p for p in gap_paths | cov_paths))
    check("ignores the non-critical Button.tsx",
          all("Button.tsx" not in p for p in gap_paths | cov_paths))
    check("exit-1 condition: at least one gap → gate fails", len(gaps) >= 1)

    # --- Fixture 2: generated file INCLUDED when --include-generated → it is then a (still ignored
    #                unless critical) path. The freezed file isn't critical, so include shouldn't add it. ---
    g2, c2 = find_gaps(rep, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=False)
    check("with --include-generated, the non-critical generated file is still not flagged",
          all("freezed.dart" not in g.path for g in g2))
    # But a *critical* generated file (e.g. a generated pricing file) WOULD surface only when included:
    lcov_crit_gen = "\n".join([
        "SF:lib/pricing/price_table.g.dart",   # generated AND critical ('pricing'/'price')
        "DA:1,0", "DA:2,0",
        "end_of_record",
    ])
    rep3 = parse_lcov(lcov_crit_gen)
    g_skip, _ = find_gaps(rep3, 80.0, DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    g_incl, _ = find_gaps(rep3, 80.0, DEFAULT_CRITICAL_PATTERNS, skip_generated=False)
    check("a generated critical file is skipped by default", len(g_skip) == 0)
    check("a generated critical file surfaces only with --include-generated", len(g_incl) == 1)

    # --- Fixture 3: dedup — the same critical file appears twice; totals merge, not double-count. -----
    dup = "\n".join([
        "SF:functions/src/payments.ts", "DA:1,1", "DA:2,0", "end_of_record",   # 1/2
        "SF:functions/src/payments.ts", "DA:3,1", "DA:4,0", "end_of_record",   # +1/2
    ])
    repd = parse_lcov(dup)
    gapsd, _ = find_gaps(repd, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    payments = [g for g in gapsd if g.path == "functions/src/payments.ts"]
    check("dedups a repeated file into ONE gap entry", len(payments) == 1)
    check("dedup merges totals (2/4 lines, 50%)",
          bool(payments) and payments[0].lines_found == 4 and payments[0].lines_hit == 2)

    # --- Fixture 4: Istanbul JSON parses and flags. -------------------------------------------------
    istanbul = {
        "/abs/functions/src/checkout.ts": {
            "path": "functions/src/checkout.ts",
            "s": {"0": 1, "1": 0, "2": 0, "3": 0},  # 1/4 → 25%
        },
        "/abs/src/util/format.ts": {
            "path": "src/util/format.ts",
            "s": {"0": 1, "1": 1},                  # covered but not critical
        },
    }
    repj = parse_coverage_json(istanbul)
    gapsj, _ = find_gaps(repj, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    check("Istanbul JSON: flags the uncovered checkout.ts",
          any(g.path == "functions/src/checkout.ts" for g in gapsj))
    check("Istanbul JSON: does not flag the non-critical format.ts",
          all("format.ts" not in g.path for g in gapsj))

    # --- Fixture 5: coverage.py JSON parses and flags. ----------------------------------------------
    covpy = {
        "files": {
            "app/billing/invoice.py": {"summary": {"num_statements": 10, "covered_lines": 3}},  # 30%
            "app/views/home.py": {"summary": {"num_statements": 4, "covered_lines": 4}},         # not critical
        }
    }
    repp = parse_coverage_json(covpy)
    gapsp, _ = find_gaps(repp, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    check("coverage.py JSON: flags the uncovered billing/invoice.py",
          any(g.path == "app/billing/invoice.py" for g in gapsp))

    # --- Fixture 6: a fully covered critical path → no gap → exit 0. --------------------------------
    clean = "\n".join([
        "SF:functions/src/payments.ts", "DA:1,1", "DA:2,1", "DA:3,1", "end_of_record",  # 100%
    ])
    repc = parse_lcov(clean)
    gapsc, coveredc = find_gaps(repc, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    check("a fully-covered critical file produces zero gaps (exit 0)", len(gapsc) == 0 and len(coveredc) == 1)

    # --- Fixture 7: a file with zero instrumentable lines is vacuously covered, never a gap. --------
    empty = "SF:functions/src/auth/empty.ts\nend_of_record"
    repe = parse_lcov(empty)
    gapse, _ = find_gaps(repe, threshold=80.0, patterns=DEFAULT_CRITICAL_PATTERNS, skip_generated=True)
    check("a zero-line critical file is not a gap (vacuously 100%)", len(gapse) == 0)

    print(f"\nSelf-test: {'ALL PASSED' if failures == 0 else f'{failures} FAILED'}")
    return 0 if failures == 0 else 3


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Anvil critical-path coverage gap finder (flags untested money/auth files, not a global %).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("report", nargs="?", help="Path to an lcov .info or coverage JSON file.")
    parser.add_argument("--threshold", type=float, default=80.0,
                        help="Line-coverage %% a critical file must meet (default: 80).")
    parser.add_argument("--critical-pattern", action="append", default=[], metavar="P",
                        help="Add a path substring/glob counted as critical (repeatable).")
    parser.add_argument("--no-default-patterns", action="store_true",
                        help="Use only --critical-pattern values (drop the built-in critical set).")
    parser.add_argument("--include-generated", action="store_true",
                        help="Do NOT skip generated/vendored files (normally leave this off).")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of the text report.")
    parser.add_argument("--quiet", action="store_true", help="Only print the summary line.")
    parser.add_argument("--self-test", action="store_true",
                        help="Run built-in correctness tests and exit.")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.report:
        parser.print_help()
        return 2

    patterns: List[str] = list(args.critical_pattern)
    if not args.no_default_patterns:
        patterns = DEFAULT_CRITICAL_PATTERNS + patterns
    if not patterns:
        print("Error: no critical patterns (you passed --no-default-patterns with no --critical-pattern).",
              file=sys.stderr)
        return 2

    path = Path(args.report)
    if not path.exists():
        print(f"Error: {path} does not exist", file=sys.stderr)
        return 2
    try:
        report = detect_and_parse(path)
    except (ValueError, OSError) as e:
        print(f"Error: could not parse {path}: {e}", file=sys.stderr)
        return 2

    gaps, covered = find_gaps(report, threshold=args.threshold, patterns=patterns,
                              skip_generated=not args.include_generated)

    if args.json:
        print(json.dumps({
            "format": report.fmt,
            "threshold": args.threshold,
            "gaps": [asdict(g) for g in gaps],
            "covered_critical": [{"path": c.path, "percent": round(c.percent, 1)} for c in covered],
            "gate": "fail" if gaps else "pass",
        }, indent=2))
    else:
        print(render_text(gaps, covered, args.threshold, report.fmt, quiet=args.quiet))

    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
