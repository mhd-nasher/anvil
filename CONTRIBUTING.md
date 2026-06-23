# Contributing to Anvil

Anvil is open source (MIT) and authored by **Mohammed Nasher** ([@mhd-nasher](https://github.com/mhd-nasher)).
Contributions are welcome — Anvil gets stronger the more real-world stacks it can test well, the sharper its
sense of *when a test isn't worth writing*, and the more failure modes its evals cover. It is part of the
[Forge](FORGE_DNA.md) suite: Cairn designs it, **Anvil proves it works**, Lens cleans it, Bastion guards it,
Relay ships it.

## Good contributions

- **New stack-test profiles** in `reference/stack-test-profiles.md` (APPLY/SUPPRESS + the right test kinds +
  the right doubles for the stack — e.g. emulator vs mock, widget vs golden, route handler vs Playwright).
- **Sharper right-level guardrails** — the more precisely Anvil distinguishes "this behavior needs a test at
  level X" from "this needs no test at all," the more it's trusted. Tighten the Right-Level Law and
  `reference/coverage-truth.md` so it never e2e-tests pure logic, unit-tests glue, or adds a test "to be
  thorough."
- **More evals** in `evals/` — *especially* new `must_not` cases (things Anvil must NOT do: mock what you don't
  own, unit-test a trivial getter, chase a vanity 100%, write an assertion-free test) **and** new `must_find`
  cases (a real untested path Anvil must cover, a bug that must get a failing regression test). Both directions
  keep it honest. A new `boundary` case (defers to Cairn/Lens/Bastion/Relay) is just as valuable.
- **New checks** (next free ID in the relevant `T-###` range) — each with **Means / Why / Applies–Doesn't
  apply / Relates-to**, a **stack note saying when to SUPPRESS it**, and an eval. A check that can't say when
  it does *not* apply is dogma, not a check.
- **Worked examples** in `examples/` — untested → tested, tagged with stable ids; showing the run output, not
  just the test code.
- **Plain-language / translation** improvements so more beginners can run the guided mode.

## How to contribute

1. Fork [github.com/mhd-nasher/anvil](https://github.com/mhd-nasher/anvil).
2. Make your change. Keep `SKILL.md` frontmatter minimal (`name`, `description`, `license` only).
3. Follow the skill-TDD loop in `evals/README.md`: add/adjust an eval, watch it **fail** without your change
   (RED), confirm it **passes** with it (GREEN), then tidy (REFACTOR). A check with no eval doesn't ship.
4. Open a pull request describing the change, the test gap it closes (or the over-test it suppresses), and the
   eval that proves it.

## Ground rules

- **Stay stack-aware** — never add a test rule without saying *when to suppress it*. A rule that fires on a
  stack it doesn't fit (a golden-test rule on a non-Flutter app, an emulator rule off Firebase) is noise, and
  noise is the thing the suite exists to kill.
- **Honor the Right-Level Law in the docs themselves** — every check, example, and workflow must respect that
  a test is matched to the *cheapest level that proves the behavior*, and that a test must name the behavior it
  protects. Don't add an example that e2e-tests pure logic, unit-tests trivial glue, or pads the suite to look
  thorough. **Over-testing and over-mocking are bugs in Anvil, not features.**
- **Be honest about scope** — Anvil produces tests and a coverage *assessment*, not a correctness *guarantee*.
  Never add language that implies "green means correct," "100% means done," or "fully tested = bug-free." A
  passing suite proves the behavior under test, and saying more is the false safety the skill is built to warn
  against. Coverage is a tool, not a target (T-040/T-041).
- **Keep money/auth/access/crypto guidance human-in-the-loop.** Anvil *proposes* the test and explains the
  behavior it locks in; the human approves. Don't add a check or example that silently enshrines behavior on a
  payout, a Security Rule, or an auth path — a test that pins wrong behavior is worse than no test.
- **Respect the boundary contract.** Anvil owns testing only. Don't add a check that re-layers code (Cairn),
  judges style (Lens), rates a vulnerability's severity (Bastion), or gates a deploy (Relay) — route it to the
  owning sibling by name. **Every new `T-###` gets an eval.**

By contributing, you agree your contribution is licensed under the project's [MIT License](LICENSE).
