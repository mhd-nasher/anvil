# Test Plan Template 📋

> A reusable, fill-in test plan for a feature or a body of code. It forces the decisions Anvil cares about
> **before** you write a line of test: which behaviors must hold, the **cheapest level** that proves each
> (T-023), the doubles you'll need, the **critical** paths and what coverage means here, the edge/error cases,
> and — just as important — what's **out of scope** (the Right-Level Law applied up front).
>
> Keep it short for a small feature; only fill what pays. Cite the `T-###` ids from `reference/checks.md` so
> the plan is traceable into the tests, the checklists, and Relay's gate. Anvil owns *testing*; this plan does
> not re-decide structure (**Cairn**), style (**Lens**), security severity (**Bastion**), or the deploy
> (**Relay**) — it references them.

---

## The blank template

```md
# Test Plan: <feature name>

## 0. Discovery (Step 0)
- Stack / test runner: <e.g. TypeScript + Vitest; Firebase emulator; Stripe test mode>
- Profile applied / suppressed: <e.g. APPLY emulator+Stripe; SUPPRESS Flutter golden>
- Complexity budget (from Cairn): <minimal | standard | full>
- Critical surface (T-002): <money path · auth/authz · validation · state transitions>

## 1. Behaviors to verify  (outcome-shaped, not implementation — T-001)
- B1: <observable behavior>
- B2: <observable behavior>
- …

## 2. Level per behavior  (cheapest level that proves it — T-023)
| Behavior | Level | Why this level (cite) |
|----------|-------|-----------------------|
| B1 | unit / integration / e2e / contract / none | T-0__ |
| B2 | … | … |

## 3. Doubles needed  (lightest that works — T-030/T-031)
| Dependency | Double | Note |
|------------|--------|------|
| <Stripe>   | port + in-memory fake / test mode + signed fixtures | don't mock the SDK (T-031); signed events (T-034) |
| <Firestore>| Firebase emulator | real query/rule semantics (T-033) |

## 4. Critical paths & coverage target  (tool, not vanity % — T-040/T-043)
- Critical files: <paths: payments / auth / pricing / rules>
- Gate: `scripts/coverage_gaps.py <report> --threshold <n>` must exit 0 (T-043)
- (No global-% target — coverage location beats amount, T-041)

## 5. Edge & error cases  (T-009/T-010)
- <empty / zero / negative / max / off-by-one / discount > price / unauthenticated / forged event>

## 6. Out of scope  (Right-Level Law — say what you are NOT testing and why)
- <trivial glue: no test — no decision to get wrong (T-023)>
- <3rd-party behavior: not ours to test (T-003)>
- <security severity → Bastion; structure → Cairn; CI gate → Relay>

## 7. Evidence plan
- RED-first for new logic / each bug (T-050/T-051); show real output before "done" (Forge DNA §3.3)
- Human approval on any money/auth behavior a test pins (Forge DNA §3.5)
```

---

## Filled example — Firebase + Stripe "create booking"

# Test Plan: Create Booking (Cloud Function + Stripe + Firestore)

## 0. Discovery (Step 0)
- **Stack / test runner:** TypeScript Cloud Functions + Vitest; Firebase emulator suite (Firestore, Auth,
  Functions); Stripe test mode with signed webhook fixtures.
- **Profile applied / suppressed:** APPLY Firebase emulator (T-033) + Stripe contract (T-034); SUPPRESS Flutter
  widget/golden (no Flutter in this unit), SUPPRESS Next.js/Playwright (no web surface here).
- **Complexity budget (from Cairn):** standard (long-lived money path).
- **Critical surface (T-002):** the charge amount, the 20% commission, the auth gate, quantity validation, the
  webhook confirmation.

## 1. Behaviors to verify (T-001)
- **B1** — Total is `unitPrice × quantity` computed **server-side** from the catalogue, never the client's number.
- **B2** — Commission is **20% of the total**, computed server-side.
- **B3** — An **unauthenticated** caller is rejected.
- **B4** — An **invalid quantity** (0, negative, > 20) is rejected before any charge.
- **B5** — A **retry** charges the card **once** (idempotency), not twice.
- **B6** — The order is written with **server-owned fields only** (owner, status, commission) — no client spread.
- **B7** — The webhook **confirms only a genuinely-paid order**, verifies the **signature**, and is **replay-safe**.

## 2. Level per behavior (T-023)
| Behavior | Level | Why this level |
|----------|-------|----------------|
| B1 total math | **unit** | pure function `computeTotal` — fast, precise, no IO (T-020) |
| B2 commission | **unit** | pure function `computeCommission` (T-020) |
| B3 auth reject | **integration** (emulator) | the gate is the function↔Auth seam (T-021) |
| B4 validation | **unit** + one integration | logic is pure (T-020); the reject-before-charge is a seam (T-021) |
| B5 idempotency | **integration** (emulator + Stripe test mode) | proves the retry path end-to-end (T-021/T-034) |
| B6 server-owned write | **integration** (emulator) | real Firestore write shape + Rules (T-021/T-033) |
| B7 webhook | **contract** (signed fixtures) | pins signature verify + replay dedupe (T-025/T-034) |
| (the booking *journey* sign-up→book→pay→confirm) | **e2e** (1 test, shared with the app suite) | top-value flow only (T-022) — not per-behavior |

## 3. Doubles needed (T-030/T-031)
| Dependency | Double | Note |
|------------|--------|------|
| Firestore / Auth | **Firebase emulator** | real query + Security-Rules semantics (T-033); per-test clear for isolation (T-006) |
| Stripe (unit) | **`PaymentCharger` port + in-memory fake** | don't mock the SDK directly (T-031); fake the port (Cairn R-006) |
| Stripe (seam) | **test mode + signed webhook fixtures** | exercises the real verify path; a forged event must be rejected (T-034) |
| Clock | **injected `now()`** | deterministic timestamps (T-005) |

## 4. Critical paths & coverage target (T-040/T-043)
- **Critical files:** `functions/src/payments.ts`, `functions/src/createBooking.ts`,
  `functions/src/stripeWebhook.ts`, `functions/src/pricing/computeTotal.ts`, `firestore.rules`.
- **Gate:** `python3 scripts/coverage_gaps.py coverage/lcov.info --threshold 85` must **exit 0** (T-043).
- **No global-% target.** A high overall number with `payments.ts` half-tested is a false signal (T-041).

## 5. Edge & error cases (T-009/T-010)
- quantity = **0** → total 0 / rejected; quantity = **−1** → rejected (T-010).
- quantity = **21** (over max) → rejected; quantity = **20** (max boundary) → allowed.
- discount **> total** → clamp to 0, never a negative charge (T-010).
- **unauthenticated** call → `unauthenticated` (T-009).
- **forged/unsigned** webhook → `400`, no order mutated (T-009/T-034).
- **replayed** genuine webhook → no-op on the second delivery (T-009).

## 6. Out of scope (Right-Level Law)
- The Flutter UI that calls this function → **not** tested here (separate widget tests, T-024).
- Stripe's *own* charge mechanics → not ours to test (T-003).
- The deploy/rollback of these functions → **Relay** (`D-###`).
- The *severity* of any auth/money weakness found → **Bastion** (B-SEC-015/060); Anvil supplies the regression
  test only (T-051).
- The structure of `createBooking.ts` if it's an untestable tangle → **Cairn** (R-037).

## 7. Evidence plan
- `computeTotal`/`computeCommission` written **RED-first** (T-050), shown failing then green.
- Each edge/error case shown passing in the emulator output (T-009/T-010).
- The forged-webhook rejection shown in real output (T-034) — the security control actually proven, not assumed.
- **Human approval** on the pinned 20% commission and the server-recompute behavior before merge (Forge DNA §3.5).
- The honesty line: these tests prove **B1–B7**; they do **not** prove the system is secure (→ Bastion) or that
  no other bug exists.
