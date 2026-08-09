<div align="center">

# 🔨 Anvil

### Where "it works" is forged into proven evidence. Part of the Forge suite.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Made by Mohammed Nasher](https://img.shields.io/badge/made%20by-Mohammed%20Nasher-1f6feb)](https://github.com/mhd-nasher)
[![AI Skill](https://img.shields.io/badge/AI-skill-8957e5)](#)
[![Part of: Forge](https://img.shields.io/badge/part%20of-Forge%20suite-555)](FORGE_DNA.md)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)
[![GitHub stars](https://img.shields.io/github/stars/mhd-nasher/anvil?style=social)](https://github.com/mhd-nasher/anvil)

**Created by [Mohammed Nasher](https://github.com/mhd-nasher) · Open source (MIT) · Free for anyone to use**

</div>

---

Anvil is a self-contained **testing engine** for AI coding assistants. You point it at code and it decides
*what* to test, writes the test at the *right level*, runs it and shows the **actual output**, proves the
critical paths are covered, and keeps the suite green and fast — turning "it works on my machine" into proven,
repeatable evidence.

An anvil is where raw metal becomes a proven tool under repeated, deliberate blows. Anvil is the same for
code: it takes "I think it works" and hammers it into tests that *prove* it works, again and again, on every
change.

**Anvil is one of eight siblings in the [Forge](FORGE_DNA.md) suite** — Helm (the product loop), Loom
(feature definition), Facet (the interface), Cairn (architecture), **Anvil (testing)**, Lens (code
quality), Bastion (security), Relay (ship & operate). They share one philosophy and a
strict boundary contract, so they compose without colliding. **Anvil owns testing**; it defers structure to
Cairn, quality to Lens, security severity to Bastion, and deploy gates to Relay.

> **Who built this?** Anvil is designed and authored by **Mohammed Nasher**
> ([@mhd-nasher](https://github.com/mhd-nasher)). Released open source under MIT — use it, fork it, ship with
> it. If it helps you, a ⭐ and a mention go a long way.

## Why Anvil is different

Most testing advice fails in one of two ways: it **misses the test that matters** (the untested money path,
the bug with no regression test), or it **buries you in tests that don't pay** (an e2e for a pure function, a
unit test for a trivial getter, 200 assertion-free tests chasing 100%). Anvil refuses both:

1. **Right level, every time.** The **Right-Level Law**: match each behavior to the *cheapest* level that
   proves it — pure logic → unit, seams → integration, journeys → e2e, trivial glue → often no test at all. It
   won't e2e your pure logic and it won't unit-test your wiring. A test must name the behavior it protects.
2. **Evidence before "done".** It never says "tested" or "passing" without showing the **actual test output**,
   and never says "covered" without showing the critical path is exercised. Assertions without output are
   forbidden.
3. **Honest that green ≠ correct.** A passing suite proves *the behavior under test*, never "this is correct"
   or "this is safe." Anvil says so plainly, and chases **meaningful** coverage of the paths that matter — not
   a vanity percentage gamed with junk tests.
4. **It's stack-aware.** It detects your real technology and picks the right tools — the Firebase emulator
   instead of hand-mocking Firestore, Stripe test mode with **signed** webhook events, Flutter widget/golden
   tests, Next.js + Playwright — and suppresses what doesn't fit. **Firebase / serverless is the flagship
   profile.**
5. **It's an advisor on the dangerous stuff.** A regression test for money, auth, access, or crypto code is
   *proposed and explained* — the human approves the behavior it locks in, because a test that enshrines wrong
   behavior is worse than no test.
6. **It's verifiable.** Anvil ships with evals that prove it activates correctly, *writes the tests that
   matter*, and *does not over-test, over-mock, or chase vanity coverage*.

## The modes

| Mode | For | Workflow |
|------|-----|----------|
| **Mode 0 — Guided Testing (Beginner)** | "I don't know how to test this." | plain-language walkthrough with progress gauges |
| **Mode A — Test a New Feature** | Designing the test strategy for new code. | decide level → write → run → prove |
| **Mode B — Add Tests to Untested Code** | A legacy/untested area needs a safety net. | characterize → pin behavior → grow coverage where it pays |
| **Mode C — Fix a Flaky/Failing Suite** | Tests are red, slow, or non-deterministic. | quarantine → find the source of non-determinism → fix |

## The lifecycle (decide → write → run → prove → keep green)

1. **Decide** what to test and at which level.
2. **Write** the test — behavior not implementation, the lightest double that works.
3. **Run** it and show the **actual output** — RED first for a new behavior or a bug.
4. **Prove coverage** of the critical paths, not a vanity percentage.
5. **Keep it green and fast** — quarantine and fix flakes, never silently skip.

## Install

**Personal skill (recommended):**

```bash
# Claude Code
cp -R anvil ~/.claude/skills/
```

Then start a new session. Anvil auto-activates when you discuss writing tests, deciding what to test, adding
coverage, fixing flaky suites, judging coverage, or doing TDD.

**Project skill:**

```bash
mkdir -p .claude/skills && cp -R anvil .claude/skills/
```

## How to use it

**Beginner — "I don't know how to test this":**
> "I wrote a function that splits a payment into commission and payout. I have no tests. Where do I start?"

Anvil runs Step 0 (detects the stack, sees the money path), then the guided mode: a plain-language walkthrough
with progress gauges, choosing the right level, writing behavior tests, and showing the run output.

**Targeted — write the right tests:**
> "Test my Stripe webhook handler — should I mock the Stripe SDK?"

Anvil contract-tests the boundary with a **signed** test-mode event, wraps Stripe behind a port instead of
mocking the SDK, and proves your verification + idempotency path runs.

**Fix a flaky suite:**
> "These tests pass locally but fail randomly in CI."

Anvil finds the source of non-determinism (wall-clock, ordering, real timers, network), fixes it at the root,
and re-runs to show it's stable — instead of adding retries that hide the flake.

## Verify it works

```bash
# Activation + behavior tests live in evals/. See evals/README.md for the skill-TDD workflow.
python3 -c "import json; json.load(open('anvil/evals/trigger-eval.json')); json.load(open('anvil/evals/evals.json')); print('evals OK')"

# The coverage-gap finder is self-tested (proves it flags untested CRITICAL paths
# and does NOT cry 'uncovered' on generated files):
python3 anvil/scripts/coverage_gaps.py --self-test
```

## Scope & honesty

Anvil produces **tests and a coverage assessment** — the right tests at the right level, run with shown output,
and a clear picture of which critical paths are exercised. It does **not**, by itself, make a system
*correct* or *bug-free*. **A green suite proves the behavior under test, never the absence of all bugs.** Anvil
is stack-aware (a test that doesn't fit your stack or doesn't pay is suppressed, with the reason stated), it
shows real output for every "passing" claim, and it leaves every change to money, auth, access, or crypto code
— and the behavior any regression test locks in — for a **human to approve**.

## The Forge suite & the boundary contract

Anvil reads the shared **[Forge DNA](FORGE_DNA.md)** and honors its boundary contract — that single file is the
entire coordination mechanism: no runtime coupling, just a shared contract every skill agrees to. Anvil
**composes with Helm, Loom, Facet, Cairn, Lens, Bastion, and Relay**:

| Sibling | Owns | How Anvil composes |
|---------|------|--------------------|
| **[Helm](https://github.com/mhd-nasher/helm)** | The product loop | A kill verdict's regression cover of what remains is Anvil's; Helm never writes tests. |
| **[Loom](https://github.com/mhd-nasher/loom)** | Feature definition & completeness | Loom's Given/When/Then acceptance criteria are Anvil's starting line — its flow map is the list of valuable paths (T-002). Loom writes no tests. |
| **[Facet](https://github.com/mhd-nasher/facet)** | The interface | Facet's component contracts and variant lists become Anvil's golden/widget tests; Facet writes none. |
| **Cairn** | Architecture & structure | Cairn says "this must be testable"; Anvil says *how*, and flags back to Cairn if the code can't be tested without a structural fix. |
| **Lens** | Code quality & review | Lens says "this is too complex to test"; Anvil confirms the testability cost — the refactor is Lens/Cairn. |
| **Bastion** | Security & resilience | Bastion says "prove this is fixed"; Anvil writes the failing **regression test** that reproduces the vuln, then confirms the fix turns it green. Severity is Bastion's call. |
| **Relay** | Ship & operate | Relay's pipeline runs Anvil's suite as the **test stage** and gates the deploy on uncovered critical paths. |

The flow is **Helm sets the course → Loom defines → Facet gives it a face → Cairn designs → Anvil proves
it works → Lens cleans → Bastion guards → Relay ships → Helm reads the results**, but each
stands alone and you can enter at any skill. Anvil never re-decides another skill's concern — it supplies the
evidence they require.

## Contributing

Anvil is open source and contributions are welcome. Open an issue or a pull request on the
[GitHub repo](https://github.com/mhd-nasher/anvil). Good contributions: new stack-test profiles, sharper
right-level guardrails, more evals (**especially `must_not` over-test / over-mock / vanity-coverage cases**),
and new worked examples. See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`evals/README.md`](evals/README.md) for
the skill-TDD workflow that keeps Anvil trustworthy.

## Author & Credits

**Anvil is created and maintained by Mohammed Nasher.**

- 👤 **Author:** Mohammed Nasher
- 🐙 **GitHub:** [@mhd-nasher](https://github.com/mhd-nasher)
- 📦 **Repository:** [github.com/mhd-nasher/anvil](https://github.com/mhd-nasher/anvil)
- 🧬 **Suite:** part of [Forge](FORGE_DNA.md) — Cairn (architecture), **Anvil (testing)**, Lens (code quality),
  [Bastion](https://github.com/mhd-nasher/bastion) (security), Relay (ship & operate).
- 💬 **Contact / questions / collaboration:** open an issue or start a discussion on the repo.

If you use Anvil in a project, a credit back to [@mhd-nasher](https://github.com/mhd-nasher) is appreciated.
See [`CITATION.cff`](CITATION.cff) for citation details.

## License

[MIT](LICENSE) © Mohammed Nasher ([@mhd-nasher](https://github.com/mhd-nasher)). Free to use, modify, and
distribute — keep the copyright and license notice.

---

<div align="center">

**Built with intent by [Mohammed Nasher](https://github.com/mhd-nasher) 🔨**

*Cairn designs it, Anvil proves it works, Lens cleans it, Bastion guards it, Relay ships it. If Anvil helped you
prove something works, drop a ⭐.*

</div>
