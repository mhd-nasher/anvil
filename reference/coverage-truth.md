# Coverage Truth — A Tool, Not a Target

> Coverage measures which lines a test *executed* — not which behaviors a test *checked*. Those are different
> things, and conflating them is how teams ship a green 95% badge over a money path that no assertion actually
> verifies. Coverage is a flashlight: it shows you the rooms nobody walked into. It is not a finish line, and
> the moment a percentage becomes a target, people hit the number with assertion-free tests and the signal
> dies. This file is the honest account of what coverage tells you, what it doesn't, and what to gate on
> instead.
>
> Anvil owns *what coverage of behavior is enough*. The merge/deploy **gate** that consumes this is **Relay's**
> (D-*); the critical paths it protects are the money/auth behaviors **Bastion** flags (B-SEC-015/063/011).
> Maps to checks **T-040, T-041, T-042, T-043**, and to `scripts/coverage_gaps.py`.

## T-040 — Coverage is a tool, not a target

**The rule:** use coverage to *find untested code*, never as a number to hit. **Why:** the instant the
percentage is the goal, the cheapest way to raise it is a test that *executes* a line without *asserting*
anything about it — coverage goes up, confidence does not. **Applies when:** always. **Relates to:** the
No-False-Alarm Law — a green coverage badge that proves nothing is a *false signal*, exactly the kind the suite
exists to kill.

```ts
// This test gives the function 100% line coverage and proves NOTHING (T-040).
test("computeCommission runs", () => {
  computeCommissionPence(5000, 2000); // called → line covered → badge goes green
  // no expect(...) — a wrong return value sails straight through
});

// This one covers the same line AND checks the behavior (this is the real test — T-002).
test("20% commission on £50 is £10", () => {
  expect(computeCommissionPence(5000, 2000)).toBe(1000);
});
```

Coverage counts the first test and the second test identically. The badge cannot tell them apart. That is the
whole problem with treating it as a target.

## Why 100% is a smell, not a trophy

Chasing 100% pushes the budget toward the *easiest* lines to cover — getters, config, generated code,
exhaustive impossible-state branches — and away from the *valuable* ones, because the valuable paths (money,
auth, edge cases) are the hard, slow tests. A codebase at 100% is usually one of two things: a tiny library
where it's cheap and honest, or a larger app where the number was *bought* with low-value tests that now have to
be maintained forever. **70% concentrated on the logic that matters beats 100% spread thin** (T-041). The goal
is not "no uncovered lines" — it's "no uncovered lines *that matter*."

> Tests cost money twice: once to write, forever to maintain. A test that covers a getter to hit a quota is a
> permanent liability with no payoff — exactly the over-testing the Right-Level Law forbids (`SKILL.md`).

## T-041 — Chase meaningful coverage, not vanity %

**The rule:** coverage *location* beats coverage *amount*. 100% on getters and config while the pricing path is
half-tested is **worse** than 70% with that 70% sitting squarely on the money/auth/validation logic. **Why:** a
bug in a getter is cheap and visible; a bug in the commission split is expensive and silent. **Applies when:**
always. **Doesn't apply:** don't celebrate a high *global* number — it tells you almost nothing about whether
the dangerous code is tested.

| Vanity coverage (looks good, proves little) | Meaningful coverage (the real thing) |
|---------------------------------------------|--------------------------------------|
| 100% lines, assertion-light tests | Every branch of the commission math asserted (T-002) |
| Getters, DTOs, config covered | Owner-vs-stranger Rules tests pass/fail correctly (T-021) |
| Generated `*.g.dart` counted | The webhook signature + idempotency path exercised (T-034) |
| One happy-path test per function | Error/unhappy paths covered (T-009) |
| A high global % on the badge | The boundaries: zero, negative, max, off-by-one (T-010) |

**Line vs branch coverage matters here.** Line coverage can read 100% while half the `if`/`else` branches never
ran — the line was *touched* on one path. Prefer **branch coverage** as the honest figure, and even then read it
as "what did I forget to test," never as a score.

## T-042 — Mutation testing is the real signal

**The rule:** a mutation test deliberately *changes* your code (flips a `>` to `>=`, swaps `+` for `-`, deletes a
line) and checks that **some test fails**. A surviving mutant — a change no test caught — reveals a test that
*covers* a line but doesn't *assert* on it. **Why:** it directly measures the thing coverage only pretends to —
"would my tests actually catch a bug here?" **Applies when:** high-value logic (pricing, commission, auth) where
you want true confidence. **Doesn't apply:** don't run mutation testing across the whole codebase on every
commit — it's expensive (it re-runs the suite per mutant). Target it at the money/auth functions.

```ts
// computeCommissionPence: round() vs floor() is a real money bug.
// A mutation tool swaps Math.round → Math.floor and re-runs the suite.
//   - If a test FAILS → the mutant is "killed" → your tests truly assert the rounding (good).
//   - If every test PASSES → the mutant "survived" → you have a coverage line with no real check.
// The £0.998-rounds-to-£1.00 boundary test (T-010) is exactly what kills that mutant.
```

If the boundary test in `what-to-test.md` exists, the `round → floor` mutant dies. If you only have the
"£50 → £10" happy-path test, the mutant *survives* — coverage was 100%, confidence was not. That gap is what
mutation testing exposes and a percentage never will.

## T-043 — Gate on uncovered critical paths, not a global %

**The rule:** a merge/CI gate should fail when a **critical path** (money, auth, validation) is untested — not
when a global percentage dips below an arbitrary threshold. **Why:** a global threshold punishes the wrong
things (it goes red because someone added an untested *getter*) and is trivially gamed with junk tests to lift
the number. Gating on *which* code is uncovered is precise and ungameable. **Applies when:** the pre-merge/CI
gate. **Relates to:** **Relay** D-* (the pipeline owns the gate mechanism; Anvil defines *what* it gates on).

```yaml
# what the gate should mean (Relay owns the pipeline; Anvil defines the rule it enforces — T-043):
#   FAIL  if a critical path (pricing.ts, commission.ts, auth-rules, webhook verify) has an
#         uncovered branch.
#   PASS  even at 72% global, as long as those critical paths are fully covered and asserted.
#   NEVER fail the build solely because a global % dipped after adding a trivial getter.
```

### `scripts/coverage_gaps.py` — the tool that does this honestly

The script reads the coverage report and flags **untested *critical* paths**, not a global figure. Crucially,
it does **not** raise false "uncovered" alarms on **generated files** (`*.g.dart`, generated clients, codecs) —
those have no hand-written logic to test (T-003), so reporting them as gaps would be noise (the No-False-Alarm
Law). It tells you the one thing worth knowing: *is there money/auth/validation code with no test on it?* That
output is what **Relay's** gate consumes.

## The honest reporting line

Never report "100% covered" as if it meant "correct" or "safe" — it means "every counted line ran at least
once," nothing more (the Honesty Contract in `SKILL.md`). When Anvil reports coverage it says **where** the
gaps are, **which** of them are on critical paths, and **what** behavior is still unproven — not a single
self-congratulatory number. A percentage with no map of where the holes are is the kind of false comfort the
suite exists to refuse.

## The judgment, in one question

For any coverage figure, ask: **does this number tell me the money/auth/validation code is *asserted* on — or
just *executed*?** If it can't distinguish those, it's a flashlight pointed at the floor. Use it to find dark
rooms (T-040), aim the light at the rooms that matter (T-041), use mutation testing to check the light is real
(T-042), and gate on dark *critical* rooms only (T-043). The finish line was never the percentage — it was the
behavior proven.

---

*Maps to checks T-040 (tool not target), T-041 (meaningful vs vanity), T-042 (mutation testing),
T-043 (gate on critical paths). Tool: `scripts/coverage_gaps.py`. The gate mechanism is Relay's D-*; the
critical behaviors are Bastion's B-SEC-* . Full catalogue: `reference/checks.md`.*
