# The TDD Loop — Red, Green, Refactor (When It Helps)

> Test-Driven Development writes the failing test *first*, then the code that makes it pass, then cleans up
> with the test as a safety net. Done where it fits, it does two things nothing else does: it proves the test
> can actually fail (a test that has never been red is a test you can't trust), and it pins your *intent*
> before the implementation can bias it. Done where it *doesn't* fit, it's ceremony — busywork that slows an
> exploratory spike or dresses up trivial wiring. This file is the loop, the honest line on when it earns its
> keep, and the one rule that is never optional: **every bug gets a failing regression test first.**
>
> Anvil owns *the TDD discipline and the regression test*. The refactor step stays within **Cairn's** structure
> and meets **Lens's** quality bar; a regression test for a **Bastion** finding is the hand-off where Bastion
> says "prove it's fixed" and Anvil supplies the proof. Maps to checks **T-050, T-051**.

## The loop

```
   ┌─────────────────────────────────────────────────────────────┐
   │  RED      Write the smallest test for the next behavior.     │
   │           Run it. Watch it FAIL for the right reason.        │  ← if it passes, the test is wrong
   │           ▼                                                  │
   │  GREEN    Write the simplest code that makes it pass.        │
   │           No more than that. Run it. Watch it PASS.          │  ← resist gold-plating here
   │           ▼                                                  │
   │  REFACTOR Clean up code AND test, suite staying green.       │
   │           The green bar is your safety net.                  │  ← Lens/Cairn territory
   └────────────────────────────┘  repeat for the next behavior  ┘
```

The order is the point. **RED first** because a test you've never seen fail might be asserting nothing (a typo'd
matcher, a wrong import, an `expect` with no subject) — you only trust a test once you've watched it go red and
then green. **GREEN simplest** because the loop pins *one* behavior at a time; over-building in green is how you
end up with untested code you wrote "while you were there." **REFACTOR last** because that's when the green bar
exists to catch a mistake — and refactoring is where the design actually improves.

## T-050 — RED-GREEN-REFACTOR when it helps

**The rule:** for new non-trivial logic and for bug fixes, write the failing test first, make it pass simplest,
then refactor green. **Why:** it guarantees the test *can* fail and pins intent before implementation. **Applies
when:** new pricing/validation/auth logic, a state machine, anything with real branches — and *always* for a bug
repro (T-051). **Doesn't apply:** exploratory spikes (you don't yet know the behavior to assert) and trivial
wiring (a one-line pass-through has no intent to pin) — TDD there is ceremony, not discipline.

### When TDD helps vs when it's ceremony

| TDD helps (do it) | TDD is ceremony (skip it) |
|-------------------|---------------------------|
| New pricing/commission/escrow logic (T-002) | An exploratory spike where the design is still unknown |
| Validation rules with real branches (T-010) | A one-line glue handler forwarding `request.auth.uid` (T-023) |
| State transitions, including illegal jumps | A trivial getter / DTO mapper (T-003) |
| **Every bug fix — non-negotiable (T-051)** | Throwaway prototype code you'll delete after the spike |
| A regression test for a Bastion finding | Generated code (`*.g.dart`, codecs) |

> For a spike, the honest move is: explore *without* tests to learn the shape, then **delete the spike and
> rebuild it test-first** once you know the behavior. The spike is a learning tool, not the deliverable — don't
> retrofit tests onto code whose design you no longer trust.

## A Firebase money-logic TDD walk-through

The scenario: a Cloud Function must split a £50.00 charge into a provider payout and platform commission, with
the commission recomputed **server-side** (never trusting the client — T-002, **Bastion** B-SEC-015/063). We
build it test-first.

**RED — write the failing test before any code exists.**

```ts
// commission.test.ts — pure logic, no emulator needed (T-020). This FAILS first: the fn doesn't exist.
import { splitCharge } from "./commission";

test("a £50.00 charge splits into £40.00 payout and £10.00 commission at 20%", () => {
  const split = splitCharge({ totalPence: 5000, commissionBps: 2000 });
  expect(split).toEqual({ payoutPence: 4000, commissionPence: 1000 });
});
```

Run it. It fails — `splitCharge is not a function`. Good: the test runs, and we've seen it red.

**GREEN — the simplest code that passes, nothing more.**

```ts
// commission.ts
export function splitCharge({ totalPence, commissionBps }:
  { totalPence: number; commissionBps: number }) {
  const commissionPence = Math.round((totalPence * commissionBps) / 10_000);
  return { commissionPence, payoutPence: totalPence - commissionPence };
}
```

Run it. Green. We resist adding rounding-mode options, currency handling, or a discount parameter "while we're
here" — none of that has a test, so none of it exists yet.

**RED again — the next behavior is the edge that breaks naive code (T-010).**

```ts
test("rounds commission to the nearest penny, and the parts always sum to the total", () => {
  const split = splitCharge({ totalPence: 999, commissionBps: 2000 }); // 199.8p commission
  expect(split.commissionPence).toBe(200);                              // rounds up
  expect(split.payoutPence + split.commissionPence).toBe(999);          // invariant: parts sum
});
```

This passes with the `Math.round` we already wrote — but writing it *first* is what forced us to *think* about
rounding and the sum-invariant, and it's the test that **kills the `round → floor` mutant** (T-042). Without
TDD discipline you'd likely have shipped the happy path and missed the boundary.

**RED — the unhappy path (T-009).**

```ts
test("rejects a negative total", () => {
  expect(() => splitCharge({ totalPence: -1, commissionBps: 2000 })).toThrow();
});
```

Fails (no guard yet). **GREEN:** add `if (totalPence < 0) throw new Error("total cannot be negative");`.

**REFACTOR — now, with a green net.** Extract a `bpsOf(amount, bps)` helper, rename for clarity — the suite
proves the behavior is unchanged at each step. This is where **Lens** (readability) and **Cairn** (structure)
take over; Anvil's job is the green bar that makes the refactor safe.

The seam test comes *after* the pure logic is solid: an emulator integration test (T-021/T-033) proves the
Cloud Function reads the rate from the server catalogue and calls `splitCharge` with the right inputs — but the
*arithmetic* stays unit-tested, never pushed up into the slow emulator (T-023).

## T-051 — Every bug gets a failing regression test first

**The rule:** before fixing *any* bug, write a test that **reproduces it and fails**; the fix is what turns it
green. **Why:** it proves the bug was real (you watched it fail), proves your fix addresses *that* bug (the same
test now passes), and keeps it dead forever (the test stays in the suite). **Applies when:** every bug fix —
this is the one non-negotiable rule in the file. **Relates to:** the suite's Evidence-Before-Done law — "fixed"
without a red-then-green test is an assertion, not evidence.

```ts
// Bug report: "a 100% discount makes the total go negative, then we charge a negative amount."
// STEP 1 — reproduce it. This test FAILS against the current (buggy) code.
test("a 100% discount floors the total at zero, never negative", () => {
  expect(applyDiscount({ subtotalPence: 5000, discountBps: 12_000 }).totalPence).toBe(0);
  // current code returns -1000 → red. We have PROVEN the bug exists.
});
// STEP 2 — fix applyDiscount to clamp at 0. The test goes green. The bug is now dead and stays dead.
```

### The Bastion hand-off (the suite in motion)

This is the same rule, applied to a security finding — the exact composition the Forge DNA describes (§4:
"Bastion says 'prove this is fixed' → Anvil writes the regression test; Relay gates the deploy on it").

```ts
// Bastion finding B-SEC-015 (CONFIRMED): the charge trusts a client-supplied amount.
// Anvil's job is NOT to judge the severity (that's Bastion's) — it's to PROVE the fix with a
// red-then-green test that reproduces the exploit, then confirms it's blocked.

// STEP 1 — RED: reproduce the vulnerability. Fails against the vulnerable code (it charges 1p).
test("[regression B-SEC-015] the server ignores a tampered client amount and charges its own price",
  async () => {
    const gateway = new FakePaymentGateway();               // wrap Stripe behind a port (T-031)
    await createCharge({ serviceId: "cleaning_regular", clientClaimedPence: 1 }, { gateway });
    expect(gateway.charges[0].amountPence).toBe(5000);      // server catalogue price, not 1p
  });

// STEP 2 — the fix (server recompute) turns it GREEN. Now:
//   • Anvil: regression test green → evidence the behavior is locked (T-051).
//   • Bastion: re-checks B-SEC-015 → CONFIRMED-FIXED, citing this test as the proof.
//   • Relay: gates the deploy on this test passing (D-*) so the fix can never silently regress.
// The human approves the behavior the test enshrines (Forge DNA §3.5) — a test that locks in
// WRONG behavior is worse than none, so the money-path assertion is reviewed, not auto-trusted.
```

That cross-skill loop — Bastion finds, Anvil proves, Relay gates, human approves — is why the suite catches a
vulnerability *and* keeps it caught.

## The judgment, in one question

Before writing code, ask: **do I already know the behavior this needs, and would it cost something to get it
wrong?** If yes → TDD it: RED first so you trust the test, GREEN simplest so you don't over-build, REFACTOR with
the net (T-050). If you're still *discovering* the shape → spike without tests, then rebuild test-first. And
whenever you're fixing a bug or a Bastion finding, there is no question to ask — the failing regression test
comes first, always (T-051).

---

*Maps to checks T-050 (RED-GREEN-REFACTOR when it helps) and T-051 (every bug gets a failing regression test
first). Composes with Cairn (refactor structure), Lens (refactor quality), Bastion ("prove it's fixed"), and
Relay (gate the deploy on it). Full catalogue: `reference/checks.md`.*
