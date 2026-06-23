# Stack Test Profiles — Apply/Suppress per Technology

> **Load this in Step 0 of every workflow.** A test that doesn't fit the stack is wasted effort, and a test at
> the wrong level for the stack is worse than none — it's slow, brittle, and erodes trust in the whole suite
> (the No-False-Alarm Law applied to testing). This file maps each stack to the test kinds that **APPLY**, the
> kinds to **SUPPRESS** (with the reason), the **test tooling** to reach for, and the **surface to test first**.
> **Firebase is the flagship profile** — the deepest, because the serverless money path is the one most often
> tested badly (mocked when it should be emulated, unsigned when it should be signed).
>
> Anvil owns *what to test and at which level*. It tests *within* **Cairn's** structure (R-037 makes the logic
> testable), proves the behavior **Bastion** flags (B-SEC-016/017/060/063), hands the suite to **Relay** to run
> in CI, and leaves code-style to **Lens**. Maps to checks **T-020…T-034**.

## How to read a profile

- **APPLY** — write this kind of test; it proves a real behavior on this stack.
- **SUPPRESS** — skip it, with the stated reason; it would be noise or duplicate cheaper coverage.
- **PARTIAL** — applies in a narrowed form; the entry says how.
- **Tooling** — the runners/harnesses Anvil reaches for on this stack.
- **Test first** — the surface Anvil covers before anything else (the money/auth path — T-002).

---

## ⭐ Flagship Profile: Firebase / Serverless / Cloud Functions

*Detect:* `firebase.json`, `functions/`, `firestore.rules`, `firestore.indexes.json`, handlers exported as
`onCall`/`onRequest`/`onDocumentCreated`, `firebase-admin`, `firebase-functions`, Stripe SDK in `functions/`.

The defining trait — **the client is hostile and the database is reachable directly from the client SDK** —
makes a specific set of tests the *primary* ones, and makes some generic backend tests irrelevant. The bugs
that hurt here are wrong queries, permissive Rules, and a money path that trusts the client.

### What APPLIES

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| **Unit-test pure handlers/logic** (pricing, commission, validation, state transitions) | **APPLY (flagship)** | Extract logic out of the `onCall` plumbing (Cairn R-037) and unit-test it with no emulator — fast, precise (T-020). The money math is first (T-002). |
| **Emulator integration** for queries, triggers, transactions | **APPLY (flagship)** | Real Firestore semantics; mocks drift from them (T-033). Run via an emulator-guarded `test:integration`, never against prod. |
| **Firestore/Storage Rules tests** with `@firebase/rules-unit-testing` | **APPLY (flagship)** | `assertSucceeds`/`assertFails` for owner-vs-stranger, missing-field, field-constraint. These are the evidence for **Bastion** B-SEC-016/017/018 (T-021). |
| **Signed Stripe webhook handler test** | **APPLY (flagship)** | Feed a `stripe.webhooks.generateTestHeaderString`-signed event so the real verification + idempotency path runs (T-034, **Bastion** B-SEC-060/061). |
| **Contract test on the event payload you rely on** | **APPLY** | Pin the fields you read off the Stripe/event object so silent drift fails loudly (T-025). |
| **Mock-vs-emulator decision** | **APPLY (flagship)** | T-033: emulator for query/Rule/trigger semantics; a mock only for a leaf you fully own. Mocking Firestore by hand is a smell. |

### What to SUPPRESS (would be noise here)

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| Hand-mocking the Firestore SDK to "unit test" a query | **SUPPRESS** | You'd be testing your mock, not Firestore (T-032). Use the emulator (T-033). |
| Testing that Firebase/Stripe themselves work | **SUPPRESS** | Don't test code you don't own (T-003). Test *your* use of them. |
| E2E-testing pure pricing/commission math | **SUPPRESS** | That's a unit test (T-023); E2E is for the booking journey only (T-022). |
| Asserting on internal call sequences of a handler | **SUPPRESS** | Implementation, not behavior (T-001) — breaks on every refactor. |

**Tooling:** Jest/Vitest for unit; the **Firebase Emulator Suite** + `@firebase/rules-unit-testing` for
integration; `stripe` test-mode SDK + `generateTestHeaderString` for webhook signing; `firebase-functions-test`
to wrap a callable's context. **Test first:** the money recomputation path, then the Rules on every
client-reachable collection, then the webhook verification path.

---

## Profile: Flutter (Dart) — the mobile app

*Detect:* `pubspec.yaml`, `flutter_test`/`integration_test` in dev-deps, `test/`, `*.dart`, `android/`+`ios/`.

Flutter has four test kinds, and the whole skill is picking the cheapest one that proves the behavior (T-024).
Keep logic *out* of widgets so it unit-tests (Cairn's Humble Object / R-037) — a fat `build()` method with
business rules inside is untestable by design.

### What APPLIES

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| **Unit-test** Dart logic and view-models (`flutter_test`) | **APPLY (flagship)** | Pricing, validation, formatters, state notifiers — pure, fast, no widget tree (T-020/T-024). |
| **Widget-test** UI behavior (`testWidgets` + `WidgetTester`) | **APPLY (flagship)** | Mount a widget, `pump`, tap, assert a `Finder` — "empty address → error shows" without a device (T-024, the integration level for the app). |
| **Golden-test** pixel-critical UI (`matchesGoldenFile`) | **APPLY (sparingly)** | Only where exact pixels matter (a branded badge, a chart). Costly and OS-fragile — use where cheaper kinds can't prove it (T-024). |
| **Integration-test** a real flow (`integration_test` package) | **APPLY (sparingly)** | The Flutter analog of E2E — the 1–2 must-work flows on a device/emulator (T-022/T-024). |

### What to SUPPRESS

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| Golden tests on every screen | **SUPPRESS** | Vanity coverage that breaks on any cosmetic change (T-041); they don't assert behavior. |
| Widget tests for pure logic already unit-tested | **SUPPRESS** | Slower copy of a unit test (T-023). |
| Emulator/Rules/webhook tests | **SUPPRESS (in the app)** | Those live in the Firebase backend profile — the app only *calls* the backend. |

**Tooling:** `flutter test` (unit + widget + golden), `integration_test` for on-device flows, `mocktail`/
`mockito` only behind a port you own (T-031). **Test first:** the earnings/price math and the booking-form
validation (T-002) — the places a bug costs the user money or blocks a booking.

---

## Profile: Next.js / React — the web front-end

*Detect:* `next.config.js`, `app/`/`pages/`, React, route handlers, `playwright.config`, Vitest/Jest.

### What APPLIES

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| **Component test** (Testing Library) for behavior | **APPLY (flagship)** | Render, interact, assert on what the user sees — not on props/state internals (T-001). |
| **Route-handler / server-action test** with its data layer | **APPLY (flagship)** | The seam where the web meets your backend; auth/authz and validation live here (T-021). |
| **Playwright E2E** over the few critical journeys | **APPLY** | Sign-up → book → pay → confirm, in a real browser (T-022) — the smoke tests **Relay** gates on. |
| **Contract test** on any API the page depends on | **APPLY** | Pin the response shape so drift fails a test, not production (T-025). |

### What to SUPPRESS

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| Snapshot-testing every component's markup | **SUPPRESS** | Brittle, low-signal; it asserts structure, not behavior (T-001) and people rubber-stamp updates. |
| E2E for form-validation branches | **SUPPRESS** | Component or unit test territory (T-023); E2E is per-journey, not per-branch. |
| Testing React/Next internals | **SUPPRESS** | Don't test the framework (T-003). |

**Tooling:** Vitest/Jest + **React Testing Library** for components/handlers; **Playwright** for E2E (with
Stripe test cards, T-034); MSW only to fake a boundary you wrapped (T-031). **Test first:** the route handlers
that touch money/auth, then the booking-form validation.

---

## Profile: Stripe (money flows) — cuts across backend and web

*Detect:* `stripe` SDK, `STRIPE_SECRET_KEY`/`STRIPE_WEBHOOK_SECRET`, a `/webhook` route, Connect/escrow logic.

Stripe is never tested against live mode and never with an unsigned body — both make the test a lie.

| Test kind | Verdict | Reason |
|-----------|---------|--------|
| **Test-mode keys + fixtures** for every Stripe-touching test | **APPLY (flagship)** | Use `sk_test_…`, test cards (`4242…`), and `stripe fixtures`/SDK builders — never a live key (T-034). |
| **Signed webhook event** through the real verification path | **APPLY (flagship)** | `stripe.webhooks.generateTestHeaderString({ payload, secret })` so `constructEvent` actually runs — an unsigned test proves nothing (T-034, **Bastion** B-SEC-060). |
| **Idempotency / replay test** | **APPLY (flagship)** | Deliver the same event id twice; assert the ledger writes once (T-034, **Bastion** B-SEC-061/062). |
| **Server-recompute test** | **APPLY (flagship)** | Send a tampered client amount; assert the server charges its *own* recomputed figure (T-002, **Bastion** B-SEC-015/063). |
| Testing Stripe's own API behavior | **SUPPRESS** | Not yours to test (T-003); pin only *your* integration point (T-025). |
| Mocking the Stripe SDK directly | **SUPPRESS** | Wrap it behind a port and fake that (T-031), or use test mode. |

```ts
// webhook.integration.test.ts — the SIGNED path is the whole point (T-034)
import Stripe from "stripe";
const secret = "whsec_test_123";
const payload = JSON.stringify({ id: "evt_1", type: "payment_intent.succeeded", data: { /* … */ } });
const header = Stripe.webhooks.generateTestHeaderString({ payload, secret });

test("a correctly signed event is accepted and processed once", async () => {
  const res1 = await handleWebhook(payload, header);  // real constructEvent runs
  const res2 = await handleWebhook(payload, header);  // same event id again (guards Bastion B-SEC-062 replay)
  expect(res1.processed).toBe(true);
  expect(res2.processed).toBe(false);                 // idempotent: no double-credit
});

test("an unsigned or wrongly signed body is rejected", async () => {
  await expect(handleWebhook(payload, "t=1,v1=deadbeef")).rejects.toThrow(); // unhappy path (T-009)
});
```

**Test first:** server recomputation of the charge/payout/commission, then webhook signature + idempotency.

---

## If the stack is unknown or mixed

Default to **APPLY the unit base** (pure logic, T-020) and the **seam tests for whatever real dependency you
confirm exists** (T-021), and **SUPPRESS every level-specific kind until you confirm the surface** — no
emulator test without Firestore, no Playwright suite without a browser app, no signed-webhook test without
Stripe. A system that spans stacks (Flutter client + Firebase backend + Next.js site) loads **each** profile
for the part it covers and tests each surface with its own profile. It is always cheaper to add a test once you
confirm the surface than to drown the suite in slow tests the system doesn't need (T-023).

---

*Maps to checks T-020 (unit), T-021 (integration/seams), T-022 (E2E), T-024 (Flutter kinds), T-025 (contract),
T-030–034 (doubles, emulator, Stripe). Full catalogue: `reference/checks.md`. Mirrors the APPLY/SUPPRESS
format of Bastion's `stack-profiles.md` so the suite reads as one mind (`../FORGE_DNA.md` §3.1).*
