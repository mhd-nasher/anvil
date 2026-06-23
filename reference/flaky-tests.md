# Flaky Tests — Why They Happen and How To Kill Them

> A flaky test is one that passes and fails on the *same* code, with no change between runs. It is the single
> most corrosive thing in a test suite, because it attacks the one property that makes a suite worth having:
> trust. The first time a green suite goes red for no reason and a re-run makes it pass, people learn to
> re-run instead of investigate. After that, a *real* failure gets re-run too — and a true regression sails
> into production behind the excuse "oh, it's just flaky." A flaky test doesn't just waste a few minutes; it
> quietly disarms the whole safety net. This file is the catalogue of causes, the fixes, and the rule that
> protects the suite while you fix them: **quarantine, never silently skip.**
>
> Anvil owns *test determinism and suite health*. A flake on a volatile dependency ties straight to **Cairn**
> R-038 (don't depend on volatile things); a flake blocking every deploy is a **Relay** pipeline emergency.
> Maps to checks **T-005, T-006, T-052, T-053**.

## The root cause is always the same

Every flaky test depends on something the test doesn't control. The behavior under test is deterministic; the
*test's environment* is not. So the cure is always the same shape: **find the uncontrolled input and take
control of it** — inject the clock, seed the randomness, isolate the state, run the real dependency in a
controlled instance (the emulator). T-005 (determinism) and T-006 (independence) are the two checks this whole
file enforces.

## The five causes (and their fixes)

### 1. Time — wall-clock and `Date.now()`

**The flake:** a test that reads the real clock fails at midnight, on a leap day, across a DST boundary, or when
"now" drifts past a hard-coded expected timestamp. **The fix:** never let production code read the clock
directly — **inject a clock** and pass a fixed time in the test (T-005).

```ts
// ❌ flaky — depends on the real wall-clock; fails when "now" crosses the boundary
export function isExpired(order: { expiresAt: number }) {
  return Date.now() > order.expiresAt;          // uncontrolled input
}

// ✅ deterministic — the clock is an injected input the test controls (Cairn R-038)
export function isExpired(order: { expiresAt: number }, now: () => number = Date.now) {
  return now() > order.expiresAt;
}

test("an order past its expiry is expired", () => {
  const fixedNow = () => 1_000;
  expect(isExpired({ expiresAt: 999 }, fixedNow)).toBe(true);   // same result every run, forever
});
```

In Flutter, `fakeAsync`/`clock` does the same; in Jest, `jest.useFakeTimers().setSystemTime(...)` freezes time
for code you can't easily inject into.

### 2. Order — tests that depend on running sequence (T-006)

**The flake:** test B passes only because test A ran first and left state behind; reorder them (or run B alone)
and B fails. **The fix:** each test sets up and tears down its **own** world; share only *read-only* fixtures,
never mutable state. Run the suite in **random order** in CI to *force* this discipline — a suite that only
passes in declaration order is hiding coupling.

```ts
// ❌ flaky — `cart` is shared mutable state; test order decides the result (violates T-006)
let cart = [];
test("adds an item", () => { cart.push("a"); expect(cart).toHaveLength(1); });
test("starts empty", () => { expect(cart).toHaveLength(0); }); // passes ONLY if it runs first

// ✅ isolated — each test owns its state; any order, any subset, same result
test("adds an item", () => { const cart = []; cart.push("a"); expect(cart).toHaveLength(1); });
test("starts empty", () => { const cart = []; expect(cart).toHaveLength(0); });
```

For the emulator, **clear Firestore between tests** (`testEnv.clearFirestore()` in `beforeEach`) so no document
leaks from one test into the next.

### 3. Network — real external calls in a test

**The flake:** a test that hits a real API or a live Stripe/Firebase endpoint fails on a slow connection, a rate
limit, a transient 503, or a CI runner with no network. **The fix:** tests must never touch the real network.
Use the **Firebase emulator** for the DB (T-033), **Stripe test mode** for payments (T-034), and a **fake
behind a port** for anything else you own (T-031). The seam is tested against a *controlled* instance, never the
internet.

```ts
// ❌ flaky — a real network call; fails on latency, rate limits, or an offline runner
const rate = await fetch("https://api.example.com/fx/gbp").then(r => r.json());

// ✅ deterministic — the dependency is wrapped in a port and faked (T-031); no network in tests
const fx = new FakeFxGateway({ gbp: 1.0 });
expect(await priceInGbp(5000, fx)).toBe(5000);
```

### 4. Concurrency — races and unawaited async

**The flake:** a missing `await`, two operations racing on the same document, a `setTimeout` the test doesn't
wait for — the test sometimes wins the race and sometimes loses it. **The fix:** `await` every promise; assert
*after* the effect has settled, not on a timer; for ordering-sensitive logic, drive it with explicit,
controlled steps rather than real concurrency.

```ts
// ❌ flaky — asserts before the async write has landed; wins/loses the race per run
placeOrder(input);                       // not awaited!
expect(orders).toHaveLength(1);          // sometimes runs before the write completes

// ✅ deterministic — wait for the effect, then assert
await placeOrder(input);
expect(orders).toHaveLength(1);
```

> **Never paper over a race with `await sleep(500)`.** A fixed sleep is itself a time-dependency (cause #1):
> it's slow on every run and *still* flaky on a slow machine. Wait for the *condition* (the document exists,
> the event fired), not for the clock.

### 5. Shared state — leaked globals, the filesystem, a real DB

**The flake:** a module-level singleton, a temp file, an env var, or a real database row that one test mutates
and another reads. **The fix:** isolate (T-006) — fresh state per test, a unique temp dir per test, the emulator
cleared between tests, no reliance on a row a previous test created. If two tests can't run in parallel without
colliding, they share state they shouldn't.

## T-005 / T-006 in one line each

- **T-005 — deterministic:** same input → same result, every run. No wall-clock, random seed, network, or
  ordering dependence. **Inject the clock, seed randomness, freeze time, use the emulator.** Ties to **Cairn
  R-038** — a test, like any code, must not depend on volatile things.
- **T-006 — independent & order-free:** no test depends on another running first or on shared mutable state;
  each builds and tears down its own world. Run CI in random order to enforce it.

*Randomness, specifically:* if the code under test uses randomness (a generated id, a sampled value), **seed the
generator** in the test so the "random" value is fixed. Unseeded randomness is just cause #1 wearing a
different hat — an uncontrolled input.

## T-052 — Keep the suite green and fast (quarantine, don't ignore)

**The rule:** a red main branch is an emergency; a slow suite gets skipped and rots. When a test goes flaky,
**quarantine it immediately** — move it to a clearly-marked quarantined group that still *runs and reports* but
doesn't block the merge — and fix it fast. Do **not** delete it or `.skip` it silently to go green. **Why:** the
flake is real information (a race, a leak, a bad dependency); deleting it throws away both the test and the
signal, and a silent skip rots into a permanent blind spot. **Applies when:** always. **Relates to:** **Relay**
runs the suite in CI and a flake there blocks every deploy — making the quarantine/fix loop urgent.

```ts
// quarantine: visible, tracked, time-boxed — NOT a silent .skip (T-052)
test.skip(
  "[QUARANTINED 2026-06-23 — owner: @anvil — JIRA-417: races on orders/{id} write] " +
  "broadcasts to providers after payment",
  async () => { /* … */ },
);
// The reason, date, owner, and ticket are IN the test. It is loud debt, not a hidden hole.
```

## T-053 — A skipped/disabled test is visible debt

**The rule:** every `skip` / `xfail` / `todo` carries a **reason and an owner**; never silently disable a test
to make the bar green. **Why:** silent skips rot into permanent blind spots — six months later nobody remembers
the test exists, let alone why it's off. **Applies when:** always. **Relates to:** the honesty line — Anvil
reports *what was skipped* and never implies a skipped test passed (the Honesty Contract in `SKILL.md`).

> The reporting discipline: when a run completes, state plainly "N passed, M quarantined (reasons/owners
> listed)." A green bar that hides three silently-skipped money-path tests is a *false signal* — exactly what
> the No-False-Alarm Law forbids. "All green" must mean all green, or it means nothing.

## The judgment, in one question

When a test flakes, ask: **what does this test depend on that it doesn't control?** It is always one of the five
— time, order, network, concurrency, or shared state. Take control of it (inject, seed, isolate, emulate), and
the flake dies for good. While you hunt it, **quarantine loudly** (T-052/T-053) so the suite stays trustworthy
and the rest of the team keeps believing the green bar — because a suite nobody trusts is a suite nobody runs.

---

*Maps to checks T-005 (determinism), T-006 (independence/order), T-052 (keep green/quarantine), T-053 (skips are
visible debt). Ties to Cairn R-038 (don't depend on volatile things); a flake in a Relay pipeline blocks every
deploy. Full catalogue: `reference/checks.md`.*
