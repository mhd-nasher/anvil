# The Test Pyramid — Choosing the Right Level

> Every behavior can be tested at more than one level, but it is only *worth* testing at one. The pyramid is
> the map from "what does this code do" to "the cheapest test that proves it." A wide base of fast unit tests,
> a thinner band of integration tests at the seams, and a few end-to-end tests over the journeys that must
> never break — that shape is healthy because it puts the most tests where they are fastest and most precise,
> and the fewest where they are slowest and most brittle. This file is the **Right-Level Law** in long form:
> match each behavior to its level, and — just as important — say when a level is the **wrong** choice.
>
> Anvil owns *what to test and at which level*. It defers code structure to **Cairn** (R-037 makes logic
> testable in the first place), code quality to **Lens**, security severity to **Bastion**, and deploy gates
> to **Relay**. This file maps directly to checks **T-020…T-025**.

## The shape, and why it is that shape

```
        /\          E2E  — a handful: sign-up → book → pay → confirm   (T-022)
       /  \
      /----\        Integration — the seams: emulator, Rules, route handlers   (T-021)
     /      \
    /--------\      Unit — the base: pure logic, fast, isolated   (T-020)
   /__________\
```

Each level up the pyramid is **slower, more brittle, and harder to diagnose** than the one below it. A unit
test fails in milliseconds and names one function. An E2E test fails in seconds-to-minutes and could mean a
real bug, a slow network, a flaky selector, or a stale fixture. So the rule is not "test everything at every
level" — it is **test each behavior once, at the lowest level that can actually prove it.** A test pushed too
high is slow and flaky for no extra confidence; a test pushed too low can't see the behavior at all.

> **The inverted pyramid is the classic failure.** When a team writes most of its tests as E2E — because
> "that's what the user does" — the suite becomes slow, flaky, and so painful that people stop running it.
> Logic coverage belongs at the base, not the tip (T-022 *doesn't apply* to pure logic).

## Level 1 — Unit tests (the base) — T-020

**What belongs here:** pure logic with no IO — pricing and commission math, validation, state-transition
rules, date/quantity calculations, a Dart view-model, a formatting helper. Anything you can call with plain
inputs and assert on plain outputs.

**Why it's the base:** unit tests are fast (the whole base runs in seconds), they fail precisely (one function,
one reason — T-004), and the *need* to unit-test a function pushes you to extract it from the plumbing, which
improves the design. That extraction is **Cairn's** job (R-037: logic must be testable without a GUI or DB);
Anvil tells you *that* it should be extracted and then tests it once it is.

**Firebase example — pure money logic, no emulator needed:**

```ts
// pricing.ts — pure: no Firestore, no Stripe, no network
export function computeCommissionPence(subtotalPence: number, rateBps: number): number {
  if (subtotalPence < 0) throw new Error("subtotal cannot be negative");
  return Math.round((subtotalPence * rateBps) / 10_000);
}
```

```ts
// pricing.test.ts — runs in milliseconds, no emulator
import { computeCommissionPence } from "./pricing";

test("20% commission on £50.00 is £10.00", () => {
  expect(computeCommissionPence(5000, 2000)).toBe(1000); // T-002 money path first
});

test("rounds to the nearest penny, not toward zero", () => {
  expect(computeCommissionPence(999, 2000)).toBe(200); // 199.8 → 200, boundary (T-010)
});

test("rejects a negative subtotal", () => {
  expect(() => computeCommissionPence(-1, 2000)).toThrow(); // unhappy path (T-009)
});
```

**When NOT to unit-test (T-023):** do not unit-test trivial glue — a one-line handler that only reads
`request.auth.uid` and forwards to a use case, a getter that returns a field, a config object. There is no
logic to break, so a unit test there only re-states the code and breaks on every rename. If a function is *all*
plumbing, the behavior worth proving lives at the seam below it — test it there (T-021) or not at all.

## Level 2 — Integration tests (the seams) — T-021

**What belongs here:** the points where *your* code meets a *real* dependency, exercised against a real-ish
instance rather than a mock:

- A **Cloud Function against the Firebase emulator suite** — real Firestore query semantics, real Auth context,
  real triggers firing (T-033: prefer the emulator over mocking the DB).
- **Firestore Security Rules** with `@firebase/rules-unit-testing` — proving an owner can read their order and a
  stranger cannot. These tests *are* the evidence **Bastion** B-SEC-016/017/018 requires.
- A **Next.js route handler** with its data layer, or a repository against a test container.
- A **Stripe webhook handler** fed a **signed** test event (T-034) — proving your verification path runs.

**Why this level exists:** most real bugs live at the seams the unit tests stubbed out — a wrong query, a Rule
that's permissive when a field is missing, a webhook body parsed after the framework already consumed it. A
unit test with a mocked Firestore can't catch a query that's wrong against *real* Firestore.

**Firebase emulator example — a real query and a real Rule:**

```ts
// orders.integration.test.ts — runs against the emulator, NOT prod (see SKILL Honesty Contract)
import { initializeTestEnvironment, assertFails, assertSucceeds } from "@firebase/rules-unit-testing";

let env: Awaited<ReturnType<typeof initializeTestEnvironment>>;

beforeAll(async () => {
  env = await initializeTestEnvironment({
    projectId: "demo-anvil",
    firestore: { rules: readFileSync("firestore.rules", "utf8") },
  });
});
afterAll(() => env.cleanup());

test("an owner can read their own order", async () => {
  const owner = env.authenticatedContext("user_123").firestore();
  await assertSucceeds(owner.doc("orders/o1").get()); // proves B-SEC-017 ownership scope
});

test("a stranger cannot read someone else's order", async () => {
  const stranger = env.authenticatedContext("user_999").firestore();
  await assertFails(stranger.doc("orders/o1").get()); // the unhappy path is the point (T-009)
});
```

> **Note on the file name.** Anvil names destructive/DB-touching tests `*-integration.test.ts` so a bare
> `npm test` excludes them, and runs them only via an emulator-guarded `npm run test:integration`. A plain
> `npm test` must never reach a real Firestore — see the suite's honesty contract.

**Flutter at this level:** a **widget test** is the integration level for the app — it mounts a real widget tree
and pumps real frames, proving "tapping *Book* with an empty address shows the error" without a device (T-024).

**When NOT to integration-test (T-021 *doesn't apply*):** don't integration-test what a unit test already
proves. If the commission math is unit-tested, do **not** also spin up the emulator to re-check the number
through a function call — that's a slower copy of a test you already have. Integration-test the *seam* (the
query, the Rule, the webhook), not the arithmetic that flows through it.

## Level 3 — End-to-end tests (the tip) — T-022

**What belongs here:** the 2–5 journeys whose breakage is unacceptable — typically *sign-up → book → pay →
confirm*. These run the real app against a real (or fully emulated) stack, the way a user does.

**Why so few:** E2E is slow and the most brittle level — a moved button, a slow network, a timing race can all
turn it red without a real regression. It earns its keep only on the highest-value flows. These are exactly the
**smoke tests Relay gates a deploy on** (T-022 → Relay).

**Next.js example — Playwright over the booking journey:**

```ts
// e2e/book-and-pay.spec.ts — Playwright, run against a seeded staging/emulated stack
import { test, expect } from "@playwright/test";

test("a signed-in customer can book and reach payment confirmation", async ({ page }) => {
  await page.goto("/book");
  await page.getByLabel("Service").selectOption("cleaning_regular");
  await page.getByLabel("Address").fill("1 Test Road, B17");
  await page.getByRole("button", { name: "Continue to payment" }).click();

  // Stripe test mode (T-034): use a test card, never a live one.
  const frame = page.frameLocator('iframe[name^="__privateStripeFrame"]');
  await frame.getByPlaceholder("Card number").fill("4242 4242 4242 4242");
  await page.getByRole("button", { name: "Pay" }).click();

  await expect(page.getByText("Booking confirmed")).toBeVisible(); // the one journey that must work
});
```

**When NOT to E2E (T-022 *doesn't apply* — the most-violated rule):** never push *logic* coverage into E2E.
If you find yourself writing an E2E test to check "the commission is 20%", stop — that is a unit test (T-020).
E2E proves the *journey wires together*; it does not prove the *math*, the *validation*, or the *edge cases*.
One E2E test per critical journey, not one per business rule. Reaching for E2E to cover a branch is the
inverted-pyramid anti-pattern.

## The healthy ratio (a guide, not a quota)

A rough, stack-typical shape — **not** a target to game (coverage is a tool, not a number — T-040):

| Level | Share | Speed | Use it for | Avoid it for |
|-------|-------|-------|------------|--------------|
| Unit (T-020) | ~70% | ms | pricing, validation, state rules, view-models | trivial glue, getters |
| Integration (T-021) | ~20% | 100s of ms–s | emulator queries, Rules, route handlers, webhooks, Flutter widgets | re-checking pure math |
| E2E (T-022) | ~10% | s–min | the 2–5 must-work journeys | any logic/branch coverage |

If your suite is mostly E2E, it is upside-down: slow, flaky, and it won't get run. If it is *all* unit with no
seam tests, the bugs at the emulator/Rules/webhook boundary are invisible. The shape is the diagnostic.

## The decision in one question

For any behavior, ask: **what is the lowest level that can actually observe this?**

- Pure input → output (a price, a validity check, a transition)? → **Unit** (T-020).
- A real query, a Rule, an auth check, a webhook, a mounted widget? → **Integration** (T-021).
- A whole user journey that must never break? → **E2E**, and only a few (T-022).
- Trivial wiring with no logic? → **often no test at all** (T-023) — and that is a correct answer, not a gap.

A test you can't justify by naming the behavior it protects is a maintenance cost with no payoff. The right
level is the cheapest one that proves the behavior — never higher "to be safe," never lower "to be thorough."

---

*Maps to checks T-020 (unit), T-021 (integration), T-022 (E2E), T-023 (right level), T-024 (Flutter kinds),
T-025 (contract). Full catalogue: `reference/checks.md`. Anti-over-testing twin: the Right-Level Law in
`SKILL.md` and the suite's Anti-Over-Engineering Law in `../FORGE_DNA.md` §3.*
