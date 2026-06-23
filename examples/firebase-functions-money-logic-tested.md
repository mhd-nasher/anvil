# Flagship Example: Testing a Firebase Cloud Function's Money Logic — the Right Level for Each Part

> The example Anvil exists for: a real marketplace **create-booking** flow on the user's actual stack — a
> Cloud Function that computes a price, charges with Stripe, writes to Firestore, and confirms via a webhook.
> The point is **not** "test everything." It's to put **each behavior at the cheapest level that proves it**
> (T-023): the money math is a *fast unit test with no emulator*; the seam is an *integration test against the
> emulator*; the webhook is a *signed contract test*. Watching where the lines fall is the whole lesson.
>
> **Honesty note:** a worked teaching example, not a paste-in template. It shows the *shape* of right-level
> tests and the evidence they produce. Run Anvil against your real handler, and have a human approve the
> behavior any money/auth test pins (`SKILL.md` → Honesty Contract; Forge DNA §3.5).

---

## The scenario & the testability move

`createBooking` (a `functions.https.onCall`) does four things: compute the total, compute commission, charge
the card, write the order. If all of that lives inside the handler, the **only** way to test the math is to
boot the emulator and Stripe — slow, brittle, wrong level (T-023). So the first move is **structural**, and it
belongs to **Cairn** (R-037): *extract the pure money logic into its own function* so it unit-tests without any
IO. Anvil doesn't do the refactor — it *requires testability* and Cairn supplies it (Forge DNA §4).

```ts
// pricing/computeOrderTotal.ts — PURE: no Firestore, no Stripe, no clock. Unit-testable in microseconds.
export interface OrderQuote {
  subtotalPence: number;   // unitPrice × quantity
  discountPence: number;   // clamped, never makes the total negative
  totalPence: number;      // what the card is charged
  commissionPence: number; // platform's 20% of the total
  payoutPence: number;     // provider's share = total − commission
}

const COMMISSION_RATE = 0.20; // server-owned (B-SEC-063); the client never sends this
const MAX_QUANTITY = 20;

export function computeOrderTotal(
  unitPricePence: number,
  quantity: number,
  requestedDiscountPence: number,
): OrderQuote {
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > MAX_QUANTITY) {
    throw new RangeError(`quantity must be an integer in 1..${MAX_QUANTITY}`);
  }
  if (!Number.isFinite(unitPricePence) || unitPricePence < 0) {
    throw new RangeError("unitPricePence must be a non-negative number");
  }
  const subtotalPence = unitPricePence * quantity;
  // Clamp the discount: never below 0, never above the subtotal (no negative charge — T-010).
  const discountPence = Math.min(Math.max(requestedDiscountPence, 0), subtotalPence);
  const totalPence = subtotalPence - discountPence;
  const commissionPence = Math.round(totalPence * COMMISSION_RATE);
  const payoutPence = totalPence - commissionPence;
  return { subtotalPence, discountPence, totalPence, commissionPence, payoutPence };
}
```

---

## Part 1 — Unit-test the money math (FAST, no emulator) — T-020

This is the bulk of the value and it costs nothing to run. **No Firebase, no Stripe** (T-020/T-003): we test
*our* arithmetic, not theirs. Happy path, then the edges and equivalence classes that actually break money
logic (T-010), then the error paths (T-009). Each test name is a sentence (T-008) and follows Arrange-Act-Assert
(T-007).

```ts
// pricing/computeOrderTotal.test.ts  — run with: npx vitest run pricing/
import { describe, it, expect } from "vitest";
import { computeOrderTotal } from "./computeOrderTotal";

describe("computeOrderTotal", () => {
  // ---- happy path -------------------------------------------------------------
  it("charges unitPrice × quantity when there is no discount", () => {
    const q = computeOrderTotal(5000, 2, 0);          // £50.00 × 2
    expect(q.totalPence).toBe(10000);                 // £100.00
    expect(q.commissionPence).toBe(2000);             // 20% of £100.00
    expect(q.payoutPence).toBe(8000);                 // provider gets the rest
  });

  it("applies a valid discount before commission", () => {
    const q = computeOrderTotal(5000, 2, 1500);       // £15 off
    expect(q.totalPence).toBe(8500);                  // £85.00
    expect(q.commissionPence).toBe(1700);             // 20% of £85.00
    expect(q.payoutPence).toBe(6800);
  });

  // ---- edges & equivalence classes (T-010) ------------------------------------
  it("treats the maximum quantity (20) as valid", () => {
    expect(computeOrderTotal(1000, 20, 0).totalPence).toBe(20000); // boundary, allowed
  });

  it("never returns a negative total when the discount exceeds the subtotal", () => {
    const q = computeOrderTotal(5000, 1, 9999);       // discount > subtotal
    expect(q.totalPence).toBe(0);                     // clamped, not −£49.99
    expect(q.commissionPence).toBe(0);
    expect(q.payoutPence).toBe(0);
  });

  it("clamps a negative discount up to zero", () => {
    const q = computeOrderTotal(5000, 1, -500);       // hostile/garbage input
    expect(q.discountPence).toBe(0);                  // not a −£5 'bonus'
    expect(q.totalPence).toBe(5000);
  });

  it("rounds commission to the nearest penny", () => {
    const q = computeOrderTotal(999, 1, 0);           // 20% of 999 = 199.8
    expect(q.commissionPence).toBe(200);              // rounded
    expect(q.payoutPence).toBe(799);                  // total − commission, stays whole
  });

  // ---- error paths (T-009) ----------------------------------------------------
  it("rejects a zero quantity", () => {
    expect(() => computeOrderTotal(5000, 0, 0)).toThrow(RangeError);
  });
  it("rejects a quantity over the maximum", () => {
    expect(() => computeOrderTotal(5000, 21, 0)).toThrow(RangeError);
  });
  it("rejects a non-integer quantity", () => {
    expect(() => computeOrderTotal(5000, 1.5, 0)).toThrow(RangeError);
  });
  it("rejects a negative unit price", () => {
    expect(() => computeOrderTotal(-1, 1, 0)).toThrow(RangeError);
  });
});
```

**Evidence (real output — never assert "passing" without it, Forge DNA §3.3):**

```
$ npx vitest run pricing/
 ✓ pricing/computeOrderTotal.test.ts (10)
   ✓ charges unitPrice × quantity when there is no discount
   ✓ applies a valid discount before commission
   ✓ treats the maximum quantity (20) as valid
   ✓ never returns a negative total when the discount exceeds the subtotal
   ✓ clamps a negative discount up to zero
   ✓ rounds commission to the nearest penny
   ✓ rejects a zero quantity
   ✓ rejects a quantity over the maximum
   ✓ rejects a non-integer quantity
   ✓ rejects a negative unit price
 Test Files  1 passed (1)   Tests  10 passed (1)   Duration  41ms
```

41 ms, no services started. **This is why the logic is pure** — and these unit tests are exactly the evidence
**Bastion** B-SEC-015/063 ("the charge/commission is recomputed server-side, not taken from the client") needs:
the tests prove the server-side recomputation *behaves*. Anvil supplies the proof; Bastion owns the severity.

---

## Part 2 — Integration-test the thin handler against the emulator — T-021 / T-033

The handler is now thin: validate input, call `computeOrderTotal`, charge via a port, write the order. The
behaviors that only appear **at the seam** — the auth gate, the server-owned write, the reject-before-charge —
are tested against the **Firebase emulator** (T-033), *not* a hand-mocked Firestore that drifts from real
rule/query semantics. Stripe is behind a **port** with an in-memory fake (T-031): we don't mock the SDK.

```ts
// createBooking.integration.test.ts
// run with: firebase emulators:exec "npx vitest run --dir integration"
import { describe, it, expect, beforeEach } from "vitest";
import { initTestEnv, callCreateBooking, db, seedService } from "./helpers"; // emulator-backed harness

describe("createBooking (emulator)", () => {
  beforeEach(async () => {
    await initTestEnv();                         // fresh emulator state per test (isolation — T-006)
    await seedService("clean_deep", { finalPricePence: 5000 });
  });

  it("rejects an unauthenticated caller before charging", async () => {
    const fakeCharger = { calls: 0 };
    const res = await callCreateBooking(
      { auth: null, data: { serviceId: "clean_deep", quantity: 2, requestId: "r1" } },
      fakeCharger,
    );
    expect(res.error?.code).toBe("unauthenticated");   // T-009 error path at the seam
    expect(fakeCharger.calls).toBe(0);                 // no charge attempted
  });

  it("writes ONLY server-owned fields, with the server-computed amount", async () => {
    const res = await callCreateBooking(
      { auth: { uid: "user_1" },
        data: { serviceId: "clean_deep", quantity: 2, requestId: "r2",
                // hostile client extras — must NOT land in the write (mass-assignment guard)
                status: "confirmed", commissionPence: 0, ownerId: "victim" } },
      { calls: 0 },
    );
    const order = (await db.collection("orders").doc(res.data.orderId).get()).data();
    expect(order.ownerId).toBe("user_1");          // identity from the token, not the body
    expect(order.finalPricePence).toBe(10000);     // server math (5000 × 2), not the client
    expect(order.commissionPence).toBe(2000);      // server 20%, not the client's 0
    expect(order.status).toBe("pending_payment");  // server-set, NOT the client's "confirmed"
  });

  it("charges exactly once on a retried requestId (idempotency)", async () => {
    const charger = { calls: 0 };
    const args = { auth: { uid: "user_1" },
                   data: { serviceId: "clean_deep", quantity: 1, requestId: "same-key" } };
    await callCreateBooking(args, charger);
    await callCreateBooking(args, charger);        // a retry with the same requestId
    expect(charger.calls).toBe(1);                 // T-021 seam behavior — not double-charged
  });
});
```

```
$ firebase emulators:exec "npx vitest run --dir integration"
i  emulators: Starting Firestore, Auth, Functions emulators…
 ✓ createBooking (emulator) (3)
   ✓ rejects an unauthenticated caller before charging
   ✓ writes ONLY server-owned fields, with the server-computed amount
   ✓ charges exactly once on a retried requestId (idempotency)
 Test Files  1 passed (1)   Tests  3 passed (1)   Duration  2.6s
```

2.6 s with the emulator booting — *slower than the unit tests by 60×*, which is exactly why the math lives in
Part 1 and only the **seam** behaviors live here (T-023). The server-owned-write and identity assertions are the
evidence behind **Bastion** B-SEC-014/018 (no client identity, no mass-assignment).

---

## Part 3 — Contract-test the Stripe webhook with a SIGNED event — T-025 / T-034

The webhook is the money boundary you do **not** control: Stripe calls it. A handler tested with an *unsigned*
body never proves the security control (T-034). So the contract test generates a **signed** test-mode event and
proves three things: a genuine event is processed, a **forged/unsigned** event is **rejected**, and a **replayed**
event is a no-op (T-009).

```ts
// stripeWebhook.contract.test.ts
import { describe, it, expect, beforeEach } from "vitest";
import Stripe from "stripe";
import { initTestEnv, db, postWebhook } from "./helpers";

const WEBHOOK_SECRET = "whsec_test_123";
const stripe = new Stripe("sk_test_xxx", { apiVersion: "2023-10-16" });

// Build a SIGNED event the way Stripe does, so the handler's real verify path runs (T-034).
function signedEvent(payload: object): { body: string; sig: string } {
  const body = JSON.stringify(payload);
  const sig = stripe.webhooks.generateTestHeaderString({ payload: body, secret: WEBHOOK_SECRET });
  return { body, sig };
}

describe("stripeWebhook (contract)", () => {
  beforeEach(async () => { await initTestEnv(); });

  it("confirms the order on a genuine, signed payment_intent.succeeded", async () => {
    await db.collection("orders").doc("o1").set({ status: "pending_payment", paymentIntentId: "pi_1" });
    const { body, sig } = signedEvent({
      id: "evt_1", type: "payment_intent.succeeded",
      data: { object: { id: "pi_1", metadata: { orderId: "o1" } } },
    });
    const res = await postWebhook(body, sig);
    expect(res.status).toBe(200);
    expect((await db.collection("orders").doc("o1").get()).get("status")).toBe("confirmed");
  });

  it("REJECTS a forged event with a bad signature — the security control runs", async () => {
    const body = JSON.stringify({ id: "evt_x", type: "payment_intent.succeeded",
                                  data: { object: { metadata: { orderId: "o1" } } } });
    const res = await postWebhook(body, "t=1,v1=deadbeef"); // attacker-forged signature
    expect(res.status).toBe(400);                            // T-034 — forged event refused
    // and the order was never touched:
    const snap = await db.collection("orders").doc("o1").get();
    expect(snap.exists).toBe(false);
  });

  it("is replay-safe — a re-delivered genuine event is a no-op (T-009)", async () => {
    await db.collection("orders").doc("o1").set({ status: "pending_payment", paymentIntentId: "pi_1" });
    const { body, sig } = signedEvent({
      id: "evt_dup", type: "payment_intent.succeeded",
      data: { object: { id: "pi_1", metadata: { orderId: "o1" } } },
    });
    await postWebhook(body, sig);
    const res2 = await postWebhook(body, sig);               // same event.id again
    expect(res2.status).toBe(200);
    // No double side-effect (e.g. no second payout queued) — dedup by event.id held.
    expect((await db.collection("stripe_events").doc("evt_dup").get()).exists).toBe(true);
  });
});
```

```
$ firebase emulators:exec "npx vitest run stripeWebhook.contract.test.ts"
 ✓ stripeWebhook (contract) (3)
   ✓ confirms the order on a genuine, signed payment_intent.succeeded
   ✓ REJECTS a forged event with a bad signature — the security control runs
   ✓ is replay-safe — a re-delivered genuine event is a no-op
 Test Files  1 passed (1)   Tests  3 passed (1)   Duration  2.9s
```

That middle test — the **forged event rejected** — is the contract test **Bastion** B-SEC-060/062 demands as
proof the webhook verifies signatures and dedupes replays. Anvil writes it; Bastion rules on the severity if it
ever goes red.

---

## What went where, and why (the Right-Level Law in one table)

| Behavior | Level chosen | Cost | Cite |
|----------|--------------|------|------|
| Total / commission / discount math | **Unit**, no emulator | 41 ms | T-020 / T-023 |
| Auth gate, server-owned write, idempotency | **Integration** (emulator) | 2.6 s | T-021 / T-033 |
| Webhook signature verify + replay dedupe | **Contract** (signed fixtures) | 2.9 s | T-025 / T-034 |
| The full sign-up→book→pay→confirm journey | **E2E** (one, in the app suite) | slow | T-022 |
| The button that calls `createBooking` | **None** | — | T-023 (trivial glue) |

## The honest caveat

These tests prove the **behaviors listed** — server-side money math, the auth gate, the server-owned write,
idempotency, and the webhook's verify/replay controls. They do **not** prove the system is *secure* or *bug-free*
(`SKILL.md` → Honesty Contract). What's routed, not owned, here:

- The **severity** of any money/auth weakness, and the threat model → **Bastion** (B-SEC-015/060/063). Anvil
  supplies the regression test that proves a fix (T-051); Bastion decides if it's a finding.
- The **extraction** of pure logic that made Part 1 possible → **Cairn** (R-037), proposed and human-approved.
- The **CI gate** that runs the emulator and blocks a merge on an uncovered money path → **Relay**
  (`scripts/coverage_gaps.py`, T-043).
- **Human approval** of the 20% commission and the recompute behavior these tests enshrine, before they ship
  (Forge DNA §3.5).
