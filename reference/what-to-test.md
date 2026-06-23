# What To Test — Behavior, Value, and What To Leave Alone

> A finite test budget spent on the wrong things buys nothing: 200 tests on getters and framework wiring while
> the commission math is half-checked is a suite that *looks* safe and isn't. This file is about **where the
> tests pay** — test *behavior*, not implementation; spend the budget on the paths where a bug costs money,
> data, or trust; and deliberately **leave alone** the code that isn't worth a test. Each item below carries an
> **"applies when"** so a beginner doesn't over-apply it and an expert can cite it.
>
> Anvil owns *what to test*. It tests the behavior **Bastion** flags (B-SEC-015/063 money, B-SEC-011 authz,
> B-SEC-040 validation) without re-deciding security severity, tests *within* **Cairn's** structure, and leaves
> readability to **Lens**. Maps to checks **T-001, T-002, T-003, T-009, T-010**.

## The first principle: test behavior, not implementation (T-001)

**What:** Assert on observable outcomes — the return value, the stored document, the emitted event, the screen
the user sees — never on internal calls, private fields, or "did it call this method in this order."
**Applies when:** always. **The tell:** if a pure refactor (rename a private helper, reorder two internal
calls, extract a function) turns a test red without any behavior changing, that test was coupled to
implementation. It tested nothing real and now costs you on every refactor.

```ts
// ❌ implementation-coupled — breaks if you rename or reorder internals, proves nothing real
expect(repo.save).toHaveBeenCalledWith(order); // tests HOW, not WHAT
expect(pricer._applyDiscountInternal).toHaveBeenCalled();

// ✅ behavioral — survives any refactor that keeps the outcome
const result = await placeOrder(input);
expect(result.totalPence).toBe(6000);          // tests WHAT the caller observes
expect(await db.doc("orders/o1").get()).toMatchObject({ status: "paid" });
```

> **The one exception isn't an exception.** A *contract test* at a true boundary (Stripe webhook signature,
> the event payload shape) asserts on an interaction — but that interaction *is* the observable behavior at
> that seam (T-025), not your internal plumbing. Owning *your* integration point is still behavior.

## The valuable paths — spend the budget here (T-002)

**What:** Prioritise the code where a bug costs money, corrupts data, or breaks trust. On this stack, in order:

1. **Money math** — pricing, commission, escrow split, payout. A wrong number here is a direct financial loss.
   *Applies when:* always, first. This is the behavior **Bastion** B-SEC-015/063 demands proof of.
2. **Validation** — what the system accepts and rejects at the door. *Applies when:* any external input
   (form, callable payload, webhook). Proves **Bastion** B-SEC-040 holds.
3. **Auth / authz logic** — who may do what; owner-vs-stranger; role checks. *Applies when:* any multi-user
   system. The Rules tests here are the evidence **Bastion** B-SEC-011/017 require.
4. **State transitions** — `draft → finding_providers → paid → completed`; the illegal jumps that must throw.
   *Applies when:* any entity with a lifecycle.
5. **Edge cases** of all the above — empty, zero, negative, max, the discount that makes a total negative
   (T-010).

**Firebase money example — the highest-value test on the stack:**

```ts
// the single most valuable test: the server must not trust the client's number (T-002)
test("the charge is recomputed server-side, ignoring a tampered client amount", async () => {
  const charged = await createCharge({
    serviceId: "cleaning_regular",
    clientClaimedPence: 1,          // attacker says "charge me 1p"
  });
  expect(charged.amountPence).toBe(5000); // server's own catalogue price — B-SEC-015/063 proven
});
```

**Applies when:** always — and the rigour is proportional to the stakes. The money path gets edge cases,
error paths, and (when you want true confidence) mutation testing (T-042). Cosmetic code gets none of that.

## Cover the unhappy paths (T-009)

**What:** Test the throws, the rejects, the validation failures, the permission-denied — not just the happy
path. **Applies when:** always for money/auth/validation code. **Why:** most production incidents live on paths
nobody tested. A function with one happy-path test and no error-path test is half-tested at best.

```ts
test("booking a past date is rejected", () => {
  expect(() => validateBooking({ at: yesterday })).toThrow("date must be in the future");
});
test("a stranger calling the cancel function is denied", async () => {
  await expect(cancelOrder({ orderId: "o1" }, strangerContext)).rejects.toThrow(/permission/i);
});
```

**Doesn't apply:** exhaustively enumerating *impossible* states is over-testing — if the type system already
makes a state unreachable, a test for it is noise (T-009 doesn't apply).

## Test boundaries and equivalence classes, not every value (T-010)

**What:** Hit the edges — empty, null, zero, negative, max, off-by-one — and **one representative per class**,
not every value in the class. **Applies when:** any numeric or validation logic (quantity, price, dates).
**Why:** edges are where logic breaks; classes keep the test count sane.

```ts
// quantity validation: 4 classes + the boundaries prove it — not 1,000 fuzzed values
test.each([
  [0, false],   // boundary: zero rejected
  [1, true],    // class: minimum valid
  [50, true],   // class: typical valid
  [999, true],  // boundary: max valid
  [1000, false],// boundary: just over max
  [-1, false],  // class: negative
])("quantity %i is valid=%s", (qty, ok) => {
  expect(isValidQuantity(qty)).toBe(ok);
});
```

**Doesn't apply:** don't fuzz a field with a thousand cases when four equivalence classes prove it — that's
slower with no added confidence.

## What is NOT worth testing (T-003)

The flip side of "test the valuable paths" is the discipline to leave the rest alone. A test you can't justify
by naming the behavior it protects is a maintenance cost with no payoff.

**Don't test framework or third-party code (T-003).** *Applies when:* always. Don't write a test that asserts
Firebase, Stripe, Flutter, or the language runtime behaves — you can't fix their code, the test is noise, and
it breaks on *their* upgrades. Test *your* logic and *your* use of them. (The thin exception: a contract test
of *your* integration point — webhook handling, the query shape — is yours to own; T-025/T-034.)

**Don't test trivial getters and pass-throughs.** *Applies when:* the "function" has no logic — a getter that
returns a field, a one-line handler that forwards `request.auth.uid` to a use case, a DTO mapper that copies
fields one-to-one. A test there only re-states the code and breaks on every rename, with zero bug-catching
power. The behavior worth proving is in the use case it forwards *to* — test that.

**Don't test generated or config code.** *Applies when:* generated clients, `*.g.dart`, serialization codecs,
constants. There's no hand-written logic to break. (`scripts/coverage_gaps.py` deliberately does **not** flag
generated files as "uncovered" — see `reference/coverage-truth.md`.)

**Don't add a test "to be thorough" or to raise a number.** *Applies when:* always — this is the
anti-over-testing rule. A test added for coverage % rather than a named behavior is exactly the vanity coverage
T-041 warns against, and a brittle high-level test that should have been a unit test is worse than no test.

| Test it | Leave it alone |
|---------|----------------|
| Pricing / commission / escrow math (T-002) | Framework internals (Firebase, Stripe, Flutter) (T-003) |
| Validation: what's accepted/rejected (T-002) | Trivial getters / one-line pass-through handlers (T-003) |
| Auth/authz: owner vs stranger (T-002) | Generated clients, codecs, `*.g.dart` (T-003) |
| State transitions, incl. illegal jumps (T-002) | DTO mappers that copy fields 1:1 |
| Error/unhappy paths (T-009) | Anything added only to raise coverage % (T-041) |
| Boundaries & equivalence classes (T-010) | Impossible states the type system already blocks (T-009) |

## The judgment, in one question

For any line of code, ask: **if this were silently wrong, would it cost money, corrupt data, or break trust —
and could a test catch it that a refactor wouldn't constantly break?** If yes, test the *behavior* at the
cheapest level that proves it (see `reference/test-pyramid.md`). If the code has no logic to break, or the only
test possible is implementation-coupled, leaving it untested is the correct answer — and saying so plainly is
honest, not lazy (the No-False-Alarm Law applied to testing).

---

*Maps to checks T-001 (behavior not implementation), T-002 (valuable paths), T-003 (don't test what you don't
own), T-009 (error paths), T-010 (boundaries & classes). Full catalogue: `reference/checks.md`. Pairs with
`reference/test-doubles.md` (T-031: don't *mock* what you don't own) and `reference/coverage-truth.md` (T-041).*
