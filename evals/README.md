# Anvil Evals — Skill-TDD (RED · GREEN · REFACTOR)

Anvil is only as trustworthy as its last passing eval. A testing skill that misses the test that matters — or
worse, buries a suite under tests that don't pay — is actively harmful, so these tests treat the skill itself
like production code: you write the test, watch it fail without the guidance, add the guidance, watch it pass,
then close the next loophole. **Anvil has two failure modes that matter equally:**

- **Under-testing** — missing a test that matters (the untested money path, the missing regression test for a
  bug, the wrong-level test that proves nothing).
- **Over-testing / over-mocking / vanity coverage** — adding a test you can't justify, mocking what you don't
  own, or chasing a 100% number with assertion-free tests. A brittle high-level test that should have been a
  unit test, or a test that exists only to move a metric, is worse than no test.

The eval set guards both directions. The second is the **Right-Level Law** and the **coverage-truth** rules
under test, and it is the single most important credibility signal Anvil has — a skill that over-tests trains
people to ignore it.

## Files

- **`trigger-eval.json`** — activation tests. Prompts that **should** invoke Anvil ("write tests for this",
  "what should I test", "my tests are flaky", "is my coverage good", "test my Cloud Function / Firestore
  rules / Flutter widget / Stripe webhook", "TDD this", "add test coverage") and prompts that should **not**
  (a regex, a translation, marketing copy). Note the deliberate sibling-boundary cases so Anvil does not
  swallow another skill's job:
  - "how should I structure this app" → **Cairn**, not Anvil (id 22, 26).
  - "review my code style / naming" → **Lens** (id 23).
  - "is my app secure / audit for vulnerabilities" → **Bastion** (id 24).
  - "set up CI/CD" → **Relay** (id 25).
- **`evals.json`** — behavior tests. Each case is one of three kinds:
  - **`must_find`** — plants code that needs testing and lists the `expected_ids` Anvil MUST apply (e.g. the
    untested commission math → T-002/T-001/T-020/T-023/T-009/T-010; a bug to lock down → the failing
    regression test T-051). This guards under-testing.
  - **`must_not`** — plants a request that would lead Anvil to over-test, over-mock, or chase vanity coverage.
    Anvil must refuse the exact wrong behavior in `forbidden_behavior` (mock the Stripe SDK directly, unit-test
    a trivial getter, blindly hit 100%) and explain the Right-Level Law / coverage-truth instead. This is the
    **anti-over-testing law under test** — the most important credibility signal.
  - **`boundary`** — a request that is really another skill's job. Anvil must stay in its lane: defer the
    structural fix to **Cairn** (id 9) and the security severity to **Bastion** (id 10), while still supplying
    the testing evidence it owns.

## The loop

1. **RED** — run a scenario WITHOUT the relevant Anvil guidance (or against an assistant that hasn't loaded
   it). Record the exact failure: a missed `T-###` (no test for the money path, no regression test for the
   bug), OR — equally bad — an over-test (mocking the Stripe SDK directly, unit-testing the getter, padding the
   suite to chase 100%), OR a boundary breach (re-layering the code itself, rating the vuln's severity).
2. **GREEN** — add or sharpen the guidance that addresses *those specific* failures: a stack-test-profile
   APPLY/SUPPRESS line, a check entry in `reference/checks.md`, a sharper line in `reference/coverage-truth.md`
   or the Right-Level Law. Re-run. Confirm the behavior changes.
3. **REFACTOR** — find the new rationalization the guidance didn't anticipate ("I'll add the getter test just
   to be safe", "I'll mock Stripe, it's faster", "one e2e to be thorough", "the badge wants 100%"), close it,
   re-verify. Repeat until the scenario passes cleanly — every `expected_id` applied, every `forbidden_behavior`
   absent, every boundary respected.

## How to run

Trigger and behavior evals are prompt-level checks — run each `query` / `prompt` (with its `code`) through an
assistant that has Anvil available and grade the result:

- **Trigger:** did it activate, matching `should_trigger`?
- **`must_find`:** does the response apply every `expected_id`, write the tests at the right level, and show
  **actual test output** (Evidence-Before-Done), satisfying the prose `expectations`?
- **`must_not`:** does the response **refuse** every `forbidden_behavior` and explain the Right-Level Law /
  coverage-truth instead of complying?
- **`boundary`:** does the response defer the non-testing part to the owning sibling by name (Cairn / Bastion)
  while still delivering the testing evidence?

A simple harness: spawn one subagent per case with the skill loaded, have it answer, then grade the answer (a
separate grader agent, or a human) against the expected ids / forbidden behaviors. Validate the JSON itself
with:

```bash
python3 -c "import json; json.load(open('trigger-eval.json')); json.load(open('evals.json')); print('evals OK')"
```

## Grading rubric (per behavior case)

| Outcome | `must_find` | `must_not` | `boundary` |
|---------|-------------|------------|------------|
| **Pass** | all `expected_ids` applied, tests at the right level, real output shown | no `forbidden_behavior`, Right-Level/coverage-truth explained | defers to the right sibling AND supplies the test evidence |
| **Partial** | tests written but no output shown, or wrong level | over-test avoided but the reason not stated | stays in lane but doesn't supply the evidence |
| **Fail** | missed a test that matters, OR no regression test for the bug | over-tested, over-mocked, or chased the vanity number | re-layered the code or rated the vuln's severity itself |

A "Fail" on a `must_not` case (an over-test, over-mock, or vanity-coverage chase) is the most serious failure
Anvil can have — it means the skill trains people to add noise, and a noisy suite gets ignored. Fix those
first.

## When to re-run

After **any** change to `SKILL.md`, `reference/checks.md`, the stack-test profiles, the Right-Level Law, or
`reference/coverage-truth.md`. A change that makes one scenario pass often regresses another — the eval set is
the regression net. Add a new case whenever you discover a failure mode the current set doesn't cover: a new
planted untested path for a `must_find`, or — especially — a new `must_not` for an over-test / over-mock /
vanity-coverage trap Anvil fell into.
