# Mode A — Test a New Feature (design the test strategy for new code)

> For someone building something new who wants the **right** tests, not all the tests. The job here is to turn
> a feature into a deliberate test strategy: list the behaviors, assign each to the **cheapest level that
> proves it** (T-023), put real rigor on the money/auth path, use TDD where it earns its keep, prove the
> *critical* paths are covered (not a vanity %), and keep the suite green and fast.
>
> Anvil owns *testing only*. It tests **within** Cairn's structure (Forge DNA §4); if the new code isn't
> testable because logic is tangled in plumbing, it names the structural fix and defers to **Cairn**. It
> routes security severity to **Bastion**, style to **Lens**, and the CI gate to **Relay**.

## Step 0: Discovery (MANDATORY — never skip)

```
[███░░░░░░░░░░░░░░░░░░] 14% — Step 0/6: Detect stack, runner, structure, budget
```

1. **Detect the stack & test runner.** Inspect `package.json` (`jest`/`vitest`/`playwright`), `pubspec.yaml`
   (`flutter_test`), `firebase.json` + emulator config, Stripe usage. Load the matching profile from
   `reference/stack-test-profiles.md` and apply its APPLY/SUPPRESS list (e.g. SUPPRESS golden tests off
   Flutter, SUPPRESS the emulator off Firebase).
2. **Read Cairn's structure & complexity budget** (Forge DNA §5). Solo/MVP → minimal test ceremony;
   team/long-lived → standard; regulated → full. You honor the *same* budget Cairn set — don't invent your own.
3. **Map the new surface.** Which of the feature's parts touch **money** (Stripe/Firestore), **auth/authz**,
   **validation**, or a **state transition**? Those get tested first and hardest (**T-002**).
4. **Gauge the user's level.** Beginner → route to `guided-testing-for-beginners.md`. Else continue here.

**Right-Level Law up front:** we will test each behavior at the lowest level that can prove it, and we will
*name a behavior to skip* if a test there can't be justified. No test added "to be thorough" (Forge DNA §3.2).

---

## Step 1: List the behaviors the feature must guarantee

```
[██████░░░░░░░░░░░░░░░] 28% — Step 1/6: Listing the behaviors to prove
```

Write the feature as a list of **observable behaviors**, in verb form — what must be true, not how it's coded
(T-001). For a "create booking" feature, for example:

- Computes the total as `price × quantity − validatedDiscount`, server-side.
- Computes a 20% commission, server-side.
- Rejects an unauthenticated caller.
- Rejects an invalid quantity (0, negative, > max).
- Charges the card exactly once even on a retry (idempotency).
- Writes the order with server-owned fields only (status, commission, owner).
- The Stripe webhook confirms only a genuinely-paid order, once.

Each line is a **behavior under test** — it names what a future test protects. Keep them outcome-shaped so the
tests survive refactors (T-001).

**Output:** the behavior list. (This is the spine of `templates/test-plan-template.md` — fill that if the
feature is non-trivial.)

---

## Step 2: Assign each behavior to the right level (the pyramid)

```
[█████████░░░░░░░░░░░░] 42% — Step 2/6: Choosing the level for each behavior
```

Match each behavior to the **cheapest level that proves it** (T-023, `reference/test-pyramid.md`). The shape is
a pyramid: many fast unit tests, fewer integration tests at the seams, a tiny few E2E on the must-work journeys.

| Behavior kind | Level | Why (cite) |
|---------------|-------|------------|
| Pure logic: price/commission math, validation rules | **Unit** | fast, precise, no IO (**T-020**) |
| A seam: Cloud Function ↔ Firestore, Security Rules, a DB query | **Integration** (emulator) | real semantics, where bugs hide (**T-021/T-033**) |
| A money boundary: Stripe webhook signature + payload | **Contract** | pins shape & verification (**T-025/T-034**) |
| A must-work journey: sign-up → book → pay → confirm | **E2E** (few) | top-value flows only (**T-022**) |
| Trivial wiring/glue with no decision | **None** | a test here is ceremony (**T-023**) |

> **Anti-inversion guard:** never push logic coverage up into E2E (the inverted-pyramid anti-pattern, T-022).
> Price math is a *unit* test, even though it's part of a payment journey. Say it out loud when you decline an
> E2E: "the math is proven by a unit test; an E2E of it would be slow and brittle for no extra proof."

**Output:** a level per behavior, with the one-line reason — the "level per behavior" column of the test plan.

---

## Step 3: TDD where it helps (and skip it where it doesn't)

```
[████████████░░░░░░░░] 57% — Step 3/6: Writing the tests, RED first where it pays
```

For **non-trivial new logic**, write the failing test **first** (T-050): it pins intent and *proves the test
can fail*. Then write the simplest code to make it green, then refactor green.

```ts
// RED first — the behaviour doesn't exist yet.
it("computes a 20% commission on the total", () => {
  expect(computeCommissionPence(10000)).toBe(2000); // fails: computeCommissionPence undefined
});
```

Run it, **see it red** (evidence the test works), then implement `computeCommissionPence`, then re-run green.

**When NOT to TDD** (`reference/tdd-loop.md`): exploratory spikes and trivial wiring — test-first there is
ceremony (T-050 "Doesn't apply"). Use judgment; TDD is a tool, not a religion.

> If the logic *can't* be unit-tested without booting Firebase or Stripe, the logic is tangled in plumbing.
> That's a **structural** fix — extract the pure function (Cairn R-037) — and you **defer it to Cairn**, you
> don't bolt a heavy integration test on to compensate.

**Output:** the unit tests for the pure logic, each shown going RED then GREEN with real output.

---

## Step 4: Money and auth get integration + contract tests

```
[███████████████░░░░░] 71% — Step 4/6: Hardening the money/auth path
```

The valuable paths (T-002) earn the heavier tests. On this stack:

- **Integration test the seam against the emulator** (T-021/T-033): run the Cloud Function and Security Rules
  in the Firebase emulator suite — *not* a hand-mocked Firestore, which drifts from real query/rule semantics.
  Prove the authz behavior: an owner can act, a non-owner is denied. These are the tests that back **Bastion**
  B-SEC-016/017/018 (Rules), B-SEC-011 (authz) — Anvil supplies the evidence Bastion's findings require.
- **Contract-test the Stripe boundary** (T-025/T-034): generate a **signed** test-mode webhook event and prove
  your handler verifies the signature, processes a genuine event, and **rejects a forged/unsigned one**. A
  handler tested with an unsigned body never proves the security control. This is the evidence behind Bastion
  B-SEC-060/062.
- **Don't mock what you don't own** (T-031): wrap Stripe/Firebase behind a small port (Cairn R-006) and fake
  *that* in unit tests; use the real emulator / test mode at the seam.

> **Human-in-the-loop:** a regression or behavior test that locks in money/payout/commission behavior is
> **proposed; the human approves the behavior it enshrines** (Forge DNA §3.5). A test that pins *wrong* money
> math is worse than no test.

**Output:** the integration tests (emulator) + the signed-webhook contract test, with real output showing the
forged-event rejection.

---

## Step 5: Prove the critical paths are covered

```
[██████████████████░░] 85% — Step 5/6: Proving critical-path coverage
```

Run coverage, then **ignore the global percentage** and check one thing: is any **critical** path (money,
auth, validation) untested? That's what `scripts/coverage_gaps.py` flags (T-041/T-043) — it reports *critical
files below threshold*, not a vanity %.

```
$ python3 scripts/coverage_gaps.py coverage/lcov.info --threshold 80
🔴 UNCOVERED CRITICAL  functions/src/payments.ts            42.0%  < 80%
✅ Covered critical    functions/src/auth/authorize.ts      91.3%
Summary: 1 critical file below threshold → exit 1
```

A red critical file is a real gap — close it (Step 4). A high *global* number with the money path half-tested
is a false signal (T-040). For your highest-value logic (pricing, auth), consider a **mutation test** (T-042)
to confirm your tests actually *assert*, not just *execute* — but target it, don't mutation-test everything.

**Output:** the coverage-gaps report showing **zero** critical paths below threshold, or the gap closed.

---

## Step 6: Keep it green and fast — hand the gate to Relay

```
[████████████████████] 100% — Step 6/6: Green, fast, gated
```

- **Keep the suite green and fast** (T-052): a slow suite gets skipped; a red main is an emergency. If any new
  test is non-deterministic (time/order/network), fix it now — inject the clock, seed randomness, isolate
  state (T-005/T-006). Don't ship a flake.
- **No silent skips** (T-053): every `skip`/`todo` carries a reason and an owner.
- **Hand the CI gate to Relay** (Forge DNA §4): Relay runs this suite as the **test stage** and gates the
  deploy on uncovered *critical* paths (T-043) — Anvil owns the tests; Relay owns the pipeline. Don't bake
  deploy logic into the tests.

**Final deliverable:**
1. The behavior list → level map (the filled test plan).
2. The unit/integration/contract tests, with **real output** (RED-then-GREEN for new logic).
3. The coverage-gaps report proving no critical path is untested.
4. **The honesty line:** what these tests prove (the listed behaviors), what they don't (the absence of all
   bugs), and the hand-offs — **Bastion** for security severity, **Lens** for test-code quality, **Relay** for
   the CI gate.
