# Test Doubles — Mocks, Stubs, Fakes, and the Emulator

> A test double is a stand-in for a real dependency so a test can run fast, isolated, and deterministic. The
> craft is choosing the **lightest** one that does the job — because every double is a lie you've told the
> test, and the heavier the lie, the more the test drifts from reality. The two failure modes are equal and
> opposite: **mocking what you don't own** (hard-coding assumptions about Stripe/Firebase you can't verify) and
> **over-mocking** (replacing so much that the test exercises your mocks, not your code). This file is the
> discipline that avoids both.
>
> Anvil owns *what to test and how to isolate it*. The *port* a double fakes is **Cairn's** structure (R-006:
> depend on an interface, not a concretion); the emulator-in-CI is **Relay's** to run; the behavior proven is
> **Bastion's** to require. Maps to checks **T-030, T-031, T-032, T-033, T-034**.

## The five doubles, lightest to heaviest

| Double | What it is | Reach for it when |
|--------|-----------|-------------------|
| **The real thing / emulator** | The actual dependency, run locally (Firebase Emulator Suite, Stripe test mode) | You can run it cheaply and want real semantics (T-033) — the *default* on this stack |
| **Fake** | A working in-memory implementation of an interface (an in-memory order repo) | You own the interface and want real behavior without IO |
| **Stub** | Returns canned answers, no logic (`getPrice()` always returns `5000`) | You need a fixed input to drive the unit under test |
| **Spy** | Records how it was called, for later inspection | You must assert an *effect happened* at a real boundary (an email was sent) |
| **Mock** | A pre-programmed object with expectations on calls/sequence | Last resort — only when the *interaction itself* is the behavior |

## T-030 — Use the lightest double that works

**The order of preference: real (emulator) → fake → stub → mock.** Reach for a mock last. **Why:** heavy mocks
couple the test to a *sequence of internal calls*; when you refactor, the calls change and the mock-laden test
goes red even though nothing broke. A fake or the emulator asserts on *outcomes*, which survive refactors
(T-001). **Applies when:** any test with a dependency.

> Rule of thumb: if you can use the emulator or a small fake, a mock is the wrong tool. A test wall-to-wall
> with `jest.fn()` and `toHaveBeenCalledWith` is usually testing its own mocks (T-032), not your code.

## T-031 — Don't mock what you don't own

**The rule:** never mock the Stripe SDK or the Firebase SDK *directly*. Wrap the third party behind your own
small interface — a **port** (Cairn R-006) — and fake *that*. **Why:** mocking a third-party API hard-codes your
*assumptions* about how it behaves; you can't verify those assumptions, and they silently rot when the vendor
ships a new SDK version. A port you own is stable, tiny, and verifiable. **Applies when:** every third-party SDK
boundary. **Relates to:** T-003 (don't *test* what you don't own — the same instinct applied to mocking).

### The pattern: wrap the SDK behind a port, fake the port

```ts
// ── 1. The port — your own tiny interface, owned by your code (Cairn R-006) ──────────────
// ports/payment-gateway.ts
export interface PaymentGateway {
  charge(input: { amountPence: number; customerId: string; idempotencyKey: string }):
    Promise<{ id: string; status: "succeeded" | "failed" }>;
}

// ── 2. The real adapter — the ONLY place the Stripe SDK is touched ────────────────────────
// adapters/stripe-payment-gateway.ts
import Stripe from "stripe";
export class StripePaymentGateway implements PaymentGateway {
  constructor(private stripe: Stripe) {}
  async charge({ amountPence, customerId, idempotencyKey }) {
    const pi = await this.stripe.paymentIntents.create(
      { amount: amountPence, currency: "gbp", customer: customerId, confirm: true },
      { idempotencyKey },                       // B-SEC-061 — real call passes the key
    );
    return { id: pi.id, status: pi.status === "succeeded" ? "succeeded" : "failed" };
  }
}

// ── 3. The fake — what your unit tests use; you OWN it, so it can't lie about Stripe ──────
// test/fakes/fake-payment-gateway.ts
export class FakePaymentGateway implements PaymentGateway {
  public readonly charges: Array<{ amountPence: number; idempotencyKey: string }> = [];
  async charge(input) {
    this.charges.push({ amountPence: input.amountPence, idempotencyKey: input.idempotencyKey });
    return { id: `fake_${this.charges.length}`, status: "succeeded" };
  }
}
```

```ts
// ── 4. The unit test — fast, no network, asserts on OUTCOMES not on Stripe internals ──────
test("placing an order charges the server-recomputed price, not the client's number", async () => {
  const gateway = new FakePaymentGateway();
  await placeOrder({ serviceId: "cleaning_regular", clientClaimedPence: 1 }, { gateway });

  expect(gateway.charges).toHaveLength(1);
  expect(gateway.charges[0].amountPence).toBe(5000);        // T-002 money path proven
  expect(gateway.charges[0].idempotencyKey).toBeTruthy();   // we DID pass a key (B-SEC-061)
});
```

The fake never claims to know Stripe's real behavior — it only honours *your* contract. The one place that
touches the real SDK (the adapter) is proven separately with **Stripe test mode and a signed webhook** (T-034),
not with a mock.

## T-032 — Don't over-mock

**The rule:** if a test mocks everything the unit touches, it tests the mocks, not the code. Mock the
*boundary*; use **real collaborators inside** the unit. **Why:** an over-mocked test stays green while the
system is broken — every interesting interaction has been replaced by a script that always agrees. **Applies
when:** always, as a smell check. **Relates to:** T-001 — over-mocking is implementation-coupling by another
name.

```ts
// ❌ over-mocked: every collaborator stubbed → this proves nothing about the real wiring
const pricer = { compute: jest.fn().mockReturnValue(5000) };
const tax    = { apply:   jest.fn().mockReturnValue(6000) };
const repo   = { save:    jest.fn() };
await placeOrder(input, { pricer, tax, repo });
expect(repo.save).toHaveBeenCalled(); // green even if placeOrder's own logic is wrong

// ✅ mock only the boundary (the gateway you don't own); use the REAL pricer + tax inside
const gateway = new FakePaymentGateway();
const result = await placeOrder(input, { gateway }); // real pricing/tax run
expect(result.totalPence).toBe(6000);               // proves the actual computation
```

> A useful self-check: **count the mocks.** One mock at the true boundary is healthy. Five mocks for one unit
> means the unit is doing too much (route it to **Cairn**/**Lens** for a structural/complexity look) *or* the
> test is mocking collaborators it should run for real.

## T-033 — Prefer the Firebase emulator over mocking the DB

**The rule:** run Firestore/Auth/Functions against the local **Emulator Suite** instead of hand-mocking
Firestore. **Why:** the emulator exercises *real* query, index, and Security-Rule semantics; a hand-rolled
Firestore mock encodes your *belief* about how a `where`/`orderBy`/Rule behaves, and that belief drifts from
reality. A query that's wrong against real Firestore will pass against your mock and fail in prod. **Applies
when:** any Firebase backend test that touches queries, triggers, transactions, or Rules. **Doesn't apply:**
SUPPRESS off the Firebase stack. **Relates to:** T-021 (seam tests), and **Relay** runs the emulator in CI.

```ts
// integration test against the emulator — real query semantics, run via test:integration only
// (NEVER against prod — see the SKILL Honesty Contract; the file is named *.integration.test.ts
//  so a bare `npm test` excludes it.)
test("findOpenOrdersForArea returns only open orders in the area, newest first", async () => {
  const db = testEnv.authenticatedContext("provider_1").firestore();
  await seedOrders(db, [
    { area: "B17", status: "open",   createdAt: t(1) },
    { area: "B17", status: "paid",   createdAt: t(2) },  // wrong status — must be excluded
    { area: "B1",  status: "open",   createdAt: t(3) },  // wrong area — must be excluded
  ]);
  const open = await findOpenOrdersForArea(db, "B17");
  expect(open.map(o => o.status)).toEqual(["open"]);     // a hand-mock would never catch a bad query
});
```

A leaf you *fully own* (a pure formatter the query result flows into) can still be a stub — the emulator is for
the **DB semantics**, not for everything.

## T-034 — Stripe: test mode, fixtures, signed webhook events

**The rule:** use Stripe **test-mode** keys and fixtures, and generate **signed** test webhook events so the
real verification + idempotency path runs. **Why:** a webhook handler tested with an *unsigned* body never
exercises the security control — the test passes while signature verification could be broken or absent. A
signed test event proves the control actually runs. **Applies when:** any Stripe integration. **Relates to:**
**Bastion** B-SEC-060 (verify signature), B-SEC-061/062 (idempotency/replay); T-025 (contract).

```ts
// the SIGNED path is the entire point — an unsigned test would prove nothing (T-034)
import Stripe from "stripe";
const secret = "whsec_test_123";                      // test-mode signing secret, never live
const payload = JSON.stringify({ id: "evt_1", type: "payment_intent.succeeded", data: { /* … */ } });
const sig = Stripe.webhooks.generateTestHeaderString({ payload, secret });

test("a correctly signed event is verified and processed exactly once", async () => {
  expect((await handleWebhook(payload, sig)).processed).toBe(true);
  expect((await handleWebhook(payload, sig)).processed).toBe(false); // replay deduped (B-SEC-062)
});
test("a forged (unsigned) event is rejected before any ledger write", async () => {
  await expect(handleWebhook(payload, "t=1,v1=forged")).rejects.toThrow(); // B-SEC-060 proven
});
```

## Choosing in one pass

1. Can I run the **real thing cheaply** (emulator, Stripe test mode)? → do that (T-033/T-034). *Default.*
2. Is it a **third party I don't own**? → wrap it behind a port and **fake the port** (T-031). Never mock the SDK.
3. Do I just need a **canned input**? → a **stub**.
4. Must I assert an **effect happened** at a real boundary? → a **spy**.
5. Is the **interaction itself** the behavior (a contract at a seam)? → a **mock**, last resort (T-030).

And after writing it, **count the mocks** (T-032): more than one at the boundary is a smell — the test may be
testing its doubles instead of your code.

---

*Maps to checks T-030 (lightest double), T-031 (don't mock what you don't own), T-032 (don't over-mock),
T-033 (emulator over DB-mock), T-034 (Stripe test mode + signed webhooks). The port pattern is Cairn R-006.
Full catalogue: `reference/checks.md`.*
