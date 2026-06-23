# Changelog

All notable changes to Anvil are documented here.

## [1.0.0] — 2026-06-23

### Anvil is born — where "it works" is forged into proven evidence

First release of Anvil as an independent, self-contained testing engine, created and authored by
**Mohammed Nasher** ([@mhd-nasher](https://github.com/mhd-nasher)). Released open source under MIT. Part of the
[Forge](FORGE_DNA.md) suite — Cairn designs it, **Anvil proves it works**, Lens cleans it, Bastion guards it,
Relay ships it (the suite's security member is [Bastion](https://github.com/mhd-nasher/bastion)).

- **Four modes:** Mode 0 — Guided Testing (beginner, plain-language with progress gauges); Mode A — Test a New
  Feature (design the test strategy); Mode B — Add Tests to Untested Code (characterize then grow coverage
  where it pays); Mode C — Fix a Flaky/Failing Suite (quarantine, find the source of non-determinism, fix).
- **Mandatory Step 0 discovery** — detect the stack and test runner, read the structure and complexity budget
  from Cairn, and map the surface to test (money path, auth/authz, validation, state transitions get tested
  first) before writing a single test.
- **Stack-aware test profiles** (`reference/stack-test-profiles.md`) — per-stack APPLY/SUPPRESS for the right
  test kinds and the right doubles: the **Firebase emulator** as the flagship (Firestore/Auth/Functions +
  rules-test SDK over hand-mocking the DB), Stripe test mode with **signed** webhook events, Flutter
  widget/golden tests, Next.js + Playwright. Tests that don't fit the stack are suppressed with a stated reason
  — so Anvil produces signal, not ceremony.
- **The T-### catalogue** (`reference/checks.md`) — every check with a stable ID across five themes: test
  design fundamentals (`T-001…T-010`), the test pyramid / right level (`T-020…T-025`), test doubles and the
  emulator (`T-030…T-034`), coverage truth (`T-040…T-043`), and the TDD loop & suite health (`T-050…T-053`).
  Each carries Means / Why / Applies–Doesn't apply / Relates-to.
- **The Right-Level Law** — Anvil's anti-over-engineering twin: write the cheapest test that proves the
  behavior, and only tests you can justify. Don't e2e-test pure logic, don't unit-test trivial glue, don't add
  a test "to be thorough" or to raise a coverage number; every test must name the behavior it protects. Mirrors
  Cairn's Anti-Over-Engineering Law and the suite's No-False-Alarm Law.
- **Coverage truth** (`reference/coverage-truth.md`) — coverage is a tool, not a target: meaningful coverage of
  the paths that matter over a vanity percentage, mutation testing as the real signal, and a merge/deploy gate
  that fails on uncovered **critical** paths rather than a dipping global number (T-040…T-043).
- **The flaky-test playbook** (`reference/flaky-tests.md`) — determinism first: inject the clock, seed
  randomness, kill order-dependence and shared mutable state; quarantine a flake immediately and fix it fast,
  never silently `.skip` it (T-005/T-006/T-052/T-053).
- **The TDD loop** (`reference/tdd-loop.md`) — RED-GREEN-REFACTOR where it helps, and the non-negotiable rule:
  every bug (and every Bastion finding) gets a **failing regression test first** that reproduces it, then the
  fix turns it green (T-050/T-051).
- **The Honesty Contract** — a passing suite proves *behavior under test*, never the absence of all bugs; green
  ≠ correct and green ≠ safe; coverage is a flashlight, not a finish line. Anvil shows the **actual test
  output** for every "passing" claim (Evidence-Before-Done) and keeps money/auth/access/crypto regression tests
  human-approved, because a test that enshrines wrong behavior is worse than no test.
- **Checklists** (`checklists/`) — `test-review.md` (is each test behavioral, deterministic, at the right
  level, naming the behavior it protects?) and `pre-merge-test-gate.md` (the critical-path gate before merge).
- **Template** (`templates/`) — `test-plan-template.md`: what to test, at which level, which doubles, which
  critical paths gate the merge.
- **Worked examples** (`examples/`) — `firebase-functions-money-logic-tested.md` (pure money logic tested
  without the emulator) and `flutter-widget-and-unit-tests.md` — each showing the run output, tagged with
  stable ids.
- **Scripts** (`scripts/`) — `coverage_gaps.py`, a **self-tested** finder that flags untested **critical**
  paths (money/auth/validation) rather than a global percentage, and does not cry "uncovered" on generated
  files.
- **Verifiable by design:** `evals/` contains activation tests (`trigger-eval.json` — should / shouldn't
  trigger, with deliberate Cairn/Lens/Bastion/Relay boundary cases) and behavior tests (`evals.json` — `must_find`
  paths it **must test**, `must_not` over-test / over-mock / vanity-coverage traps it **must refuse**, and
  `boundary` cases it must defer), with a skill-TDD guide (`evals/README.md`). Anvil's behavior is verifiable;
  run the evals after any change.
