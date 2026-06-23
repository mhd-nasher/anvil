# Anvil Checks — The Testing Catalogue

> This is the enforceable layer of Anvil. Every check has a **stable ID** (`T-###`), what it means, why it
> matters, **when it applies** and **when it does NOT** (the anti-over-testing judgment), and how it
> **relates to** the sibling skills in the Forge suite (`../FORGE_DNA.md`). These IDs are cited by Anvil's
> workflows, checklists, templates, examples, and evals.
>
> Anvil owns *what to test, at which level, and what coverage of behavior is enough.* It does not re-layer
> code (**Cairn** owns structure), judge code style (**Lens**), rule on vulnerabilities (**Bastion**), or
> gate deploys (**Relay**) — it gives those skills the **evidence** they ask for. A test proves *behavior*,
> not the absence of all bugs — see the Honesty Contract in `SKILL.md`.

## ID map

| Range | Theme |
|-------|-------|
| `T-001…T-010` | Test design fundamentals (behavior, focus, determinism) |
| `T-020…T-025` | The test pyramid — choosing the right level |
| `T-030…T-034` | Test doubles — mocks, stubs, fakes, the emulator |
| `T-040…T-043` | Coverage truth — meaningful vs vanity |
| `T-050…T-053` | TDD loop & keeping the suite healthy |

Each entry: **Means** · **Why** · **Applies / Doesn't apply** · **Relates to**.

---

## Test design fundamentals

### T-001 — Test behavior, not implementation
**Means:** Assert on observable outcomes (return value, stored state, emitted event), not on internal calls or
private structure. **Why:** Implementation-coupled tests break on every refactor and test nothing real.
**Applies:** always. **Doesn't apply:** never — but a contract/interaction test at a true boundary (T-025) is
behavior at that boundary, not implementation. **Relates to:** Lens `Q-*` refactors stay green only if tests
are behavioral.

### T-002 — Test the valuable paths first
**Means:** Prioritize money math, pricing/commission, validation, auth/authz logic, state transitions, and
edge cases — the code where a bug costs money, data, or trust. **Why:** Test budget is finite; spend it where
failure hurts. **Applies:** always; on this stack the Stripe/Firestore money path is first. **Doesn't apply:**
don't spend the same rigor on cosmetic or trivial code. **Relates to:** **Bastion** B-SEC-015/063 (money
recomputation) and B-SEC-011 (authz) — Anvil writes the tests that prove these behave.

### T-003 — Don't test what you don't own
**Means:** Don't write tests that assert the behavior of Firebase, Stripe, Flutter, or the language runtime —
test *your* logic and *your* use of them. **Why:** You can't fix their code; such tests are noise and break on
their upgrades. **Applies:** always. **Doesn't apply:** a thin contract test of *your* integration point
(webhook signature handling, query shape) is yours to own (T-025/T-034). **Relates to:** T-031 (don't mock
what you don't own).

### T-004 — One reason to fail per test
**Means:** Each test pins one behavior; a failure names one cause. Avoid 15-assertion mega-tests. **Why:** A
focused failure is a diagnosis; a broad one is a mystery. **Applies:** always. **Doesn't apply:** a single
scenario may legitimately assert a few related facets of one outcome — don't split to the point of
unreadability.

### T-005 — Tests must be deterministic
**Means:** Same input → same result, every run. No dependence on wall-clock, random seeds, network, ordering,
or real time. Inject the clock; seed randomness; freeze time. **Why:** Flaky tests destroy trust in the whole
suite (`reference/flaky-tests.md`). **Applies:** always. **Relates to:** Cairn R-038 (don't depend on volatile
things); a flaky test in a **Relay** pipeline blocks every deploy.

### T-006 — Tests are independent and order-free
**Means:** No test depends on another running first or on shared mutable state; each sets up and tears down its
own world. **Why:** Hidden coupling causes order-dependent flakes and false greens. **Applies:** always.
**Doesn't apply:** a shared *read-only* fixture is fine; shared *mutable* state is not.

### T-007 — Arrange–Act–Assert clarity
**Means:** Structure each test as setup → the one action → the assertion, readable top to bottom. **Why:** A
test is also documentation; clarity is its second job. **Applies:** always. **Relates to:** **Lens** Q-* —
test code is code; it gets the same readability bar.

### T-008 — Test names state the behavior
**Means:** `chargesNothingWhenCartIsEmpty`, not `test1`. The name reads as a sentence about expected behavior.
**Why:** A failing test name should tell you what broke without opening it. **Applies:** always.

### T-009 — Cover error paths, not just the happy path
**Means:** Test the throws, the rejects, the validation failures, the permission-denied — the unhappy paths are
where bugs hide. **Why:** Most production incidents live on paths nobody tested. **Applies:** always for
money/auth/validation code. **Doesn't apply:** exhaustively enumerating impossible states is over-testing.

### T-010 — Test boundaries and equivalence classes
**Means:** Hit the edges — empty, null, zero, negative, max, off-by-one, the discount that makes a total
negative — and one representative per class, not every value. **Why:** Edges are where logic breaks; classes
keep the count sane. **Applies:** always for numeric/validation logic (e.g. quantity, price). **Doesn't apply:**
don't fuzz a field with 1,000 cases when 4 classes prove it. **Relates to:** **Bastion** B-SEC-040 (input
validation) — the tests prove the validation holds.

---

## The test pyramid — choosing the right level

### T-020 — Unit-test pure logic (the base)
**Means:** The bulk of tests are fast, isolated unit tests over pure functions (pricing, validation, policy)
with no IO. **Why:** Fast feedback, precise failures; they shape testable design. **Applies:** wherever pure
logic exists — extract it so it can be unit-tested (Cairn R-037). **Doesn't apply:** glue/wiring code isn't
worth a unit test (T-023). **Relates to:** Cairn R-037 (testability without GUI/DB).

### T-021 — Integration-test the seams
**Means:** Test where your code meets a real dependency: a Cloud Function against the Firebase emulator,
Firestore Security Rules with the rules-test SDK, a Next.js route handler with its DB, a repository against a
test container. **Why:** Most real bugs live at the seams the unit tests stubbed out. **Applies:** the money
path, Rules, auth, and any non-trivial data access. **Doesn't apply:** don't integration-test what a unit test
already proves. **Relates to:** **Bastion** B-SEC-016/017/018 — Rules tests prove the access rules behave.

### T-022 — E2E-test only the critical journeys
**Means:** A small number of end-to-end tests over the few journeys that *must* work (sign-up → book → pay →
confirm). **Why:** E2E is slow and brittle; it earns its keep only on top-value flows. **Applies:** the 2–5
journeys whose breakage is unacceptable. **Doesn't apply:** never push logic coverage into E2E — that's the
inverted-pyramid anti-pattern. **Relates to:** **Relay** — these are the smoke tests a deploy gates on.

### T-023 — Right level: don't e2e pure logic, don't unit-test glue
**Means:** Match each behavior to the cheapest level that proves it. Pure math → unit. Seam → integration.
Whole journey → E2E. Trivial wiring → often no test at all. **Why:** Wrong-level tests are slow, brittle, or
pointless. This is the **Right-Level Law** in catalogue form. **Applies:** every test decision. **Relates to:**
the suite's Anti-Over-Engineering Law (`../FORGE_DNA.md` §3.2).

### T-024 — Flutter: pick the right test kind
**Means:** Unit-test Dart logic/view-models; widget-test UI behavior; golden-test pixel-critical UI sparingly;
integration-test a real flow. Keep logic out of widgets so it unit-tests (Cairn). **Why:** Golden/integration
tests are costly; use them only where cheaper kinds can't prove the behavior. **Applies:** Flutter apps.
**Doesn't apply:** SUPPRESS on non-Flutter stacks. **Relates to:** Cairn mobile profile (Humble Object).

### T-025 — Contract-test external boundaries
**Means:** Pin the shape and handling of your integration with an external system — Stripe webhook signature
verification, the event payload you rely on, an API response contract. **Why:** Silent contract drift breaks
money flows. **Applies:** Stripe webhooks, third-party APIs. **Relates to:** **Bastion** B-SEC-060 (verify
webhook signature) — the contract test proves your verification path runs; T-034.

---

## Test doubles — mocks, stubs, fakes, the emulator

### T-030 — Use the lightest double that works
**Means:** Prefer the real thing (emulator) → a fake (in-memory implementation) → a stub → a mock, in that
order. Reach for a mock last. **Why:** Heavy mocks couple tests to call sequences and rot. **Applies:** any
test with a dependency. **Relates to:** `reference/test-doubles.md`.

### T-031 — Don't mock what you don't own
**Means:** Don't mock the Stripe or Firebase SDK directly. Wrap it behind your own small interface (a port —
Cairn R-006) and fake *that*. **Why:** Mocking a third-party API hard-codes assumptions you can't verify and
breaks on their upgrades. **Applies:** all third-party SDK boundaries. **Relates to:** Cairn R-006/R-031;
T-003.

### T-032 — Don't over-mock
**Means:** If a test mocks everything the unit touches, it tests the mocks, not the code. Mock the boundary,
use real collaborators inside the unit. **Why:** Over-mocked tests pass while the system is broken. **Applies:**
always as a smell check. **Relates to:** T-001 (behavior not implementation).

### T-033 — Prefer the Firebase emulator over mocking the DB
**Means:** Run Firestore/Auth/Functions against the local emulator suite instead of hand-mocking Firestore.
**Why:** The emulator exercises real query/rule semantics; mocks drift from them. **Applies:** Firebase backend
tests. **Doesn't apply:** SUPPRESS off the Firebase stack. **Relates to:** **Relay** — the emulator runs in CI;
T-021.

### T-034 — Stripe: test mode, fixtures, signed webhook events
**Means:** Use Stripe test-mode keys and fixtures; generate **signed** test webhook events to exercise the real
verification + idempotency path. **Why:** A webhook handler tested with an unsigned body never proves the
security control. **Applies:** any Stripe integration. **Relates to:** **Bastion** B-SEC-060/061/062; T-025.

---

## Coverage truth

### T-040 — Coverage is a tool, not a target
**Means:** Use coverage to find *untested* code, not as a number to hit. **Why:** Optimizing the percentage
produces assertion-free tests that cover lines without checking behavior. **Applies:** always. **Relates to:**
the No-False-Alarm Law — a green coverage badge that proves nothing is a false signal.

### T-041 — Chase meaningful coverage, not vanity %
**Means:** 100% on getters and config while the money path is half-tested is worse than 70% concentrated on the
logic that matters. **Why:** Coverage location beats coverage amount. **Applies:** always. **Doesn't apply:**
don't celebrate a high global number. **Relates to:** `scripts/coverage_gaps.py` flags untested *critical*
paths, not global %.

### T-042 — Mutation testing is the real signal
**Means:** A mutation test changes the code and checks a test fails; surviving mutants reveal tests that cover
but don't *assert*. **Why:** It measures whether your tests would actually catch a bug. **Applies:** high-value
logic (pricing, auth) when you want true confidence. **Doesn't apply:** don't mutation-test the whole codebase
on every commit — it's expensive; target it.

### T-043 — Gate on uncovered critical paths, not a global %
**Means:** A merge/deploy gate should fail when a *critical* path (money, auth, validation) is untested — not
when a global percentage dips. **Why:** A global threshold punishes the wrong things and is gamed with junk
tests. **Applies:** the pre-merge/CI gate. **Relates to:** **Relay** D-* (the pipeline gate); `coverage_gaps.py`.

---

## TDD loop & suite health

### T-050 — RED-GREEN-REFACTOR when it helps
**Means:** For new logic and bug fixes, write the failing test first, make it pass simplest, then refactor
green. **Why:** It pins intent and guarantees the test can fail. **Applies:** new non-trivial logic, bug repros.
**Doesn't apply:** exploratory spikes and trivial wiring — TDD there is ceremony (`reference/tdd-loop.md`).

### T-051 — Every bug gets a failing regression test first
**Means:** Before fixing a bug (or a **Bastion** finding), write a test that reproduces it and fails; the fix
turns it green. **Why:** Proves the bug existed and that it stays dead. **Applies:** every bug fix — this is the
non-negotiable one. **Relates to:** **Bastion** "prove it's fixed" → Anvil supplies the regression test; the
suite's Evidence-Before-Done law.

### T-052 — Keep the suite green and fast
**Means:** A red main is an emergency; a slow suite gets skipped. Quarantine a flaky test immediately and fix it
fast, don't delete or `.skip` it silently. **Why:** Trust and speed are what make a suite get run. **Applies:**
always. **Relates to:** `reference/flaky-tests.md`; **Relay** runs it in CI.

### T-053 — A skipped/disabled test is visible debt
**Means:** Every `skip`/`xfail`/`todo` carries a reason and an owner; never silently disable to go green.
**Why:** Silent skips rot into permanent blind spots. **Applies:** always. **Relates to:** the honesty line —
report what was skipped, never imply it passed.

---

## Coverage at a glance

| Theme | IDs | Count |
|-------|-----|-------|
| Fundamentals | T-001…T-010 | 10 |
| Pyramid / levels | T-020…T-025 | 6 |
| Doubles | T-030…T-034 | 5 |
| Coverage truth | T-040…T-043 | 4 |
| TDD & health | T-050…T-053 | 4 |

Adding a check: take the next free ID in its range, give it Means/Why/Applies-Doesn't-apply/Relates-to, and add
an eval (`evals/README.md`). A check that can't say when it does **not** apply is dogma, not a check — it
doesn't belong here (the No-False-Alarm Law applied to Anvil itself).
