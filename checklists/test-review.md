# Test Review Checklist 🔨

> Use this when reviewing a body of **tests** (a new suite, a PR's tests, an inherited test folder) for whether
> they prove the right things at the right level. It mirrors Bastion's tickable format — each item has a stable
> code (`A-TST-###`), a concrete `*Check:*` (how to verify it on *this* stack), and the `*ID:*` it maps to in
> `reference/checks.md`. **It is a guide, not a guarantee:** a ticked box means *the tests look right here*, not
> that the code is correct or safe.
>
> **Run Step 0 first** (`SKILL.md` → Discovery): detect the stack, load its profile, and **suppress whole
> sections that don't fit** — Flutter widget/golden items off a Flutter app, the emulator section off a
> non-Firebase backend, Stripe items where there's no payments, are noise not findings. Every item obeys the
> **Right-Level Law** (`SKILL.md`) and the No-False-Alarm Law (`../FORGE_DNA.md` §3.2): don't demand a test the
> stack doesn't need.
>
> Anvil owns *testing only*. Where a finding is really about code structure (untestable tangle → **Cairn**),
> test-code style (**Lens**), a vulnerability's severity (**Bastion**), or the CI gate (**Relay**), route it by
> name — don't re-decide it here.

---

## 0. Before you start

- [ ] **A-TST-001** Stack detected and profile loaded; inapplicable sections suppressed with a reason.
  *Check:* Inspect `package.json` (`jest`/`vitest`/`playwright`), `pubspec.yaml` (`flutter_test`),
  `firebase.json` (emulator), Stripe usage; record the profile and what was suppressed. *ID:* Step 0 (`SKILL.md`).

- [ ] **A-TST-002** The valuable paths are identified and tested first.
  *Check:* Money math (price/commission), auth/authz, validation, state transitions each have tests; cosmetic
  code is not over-tested. *ID:* T-002.

---

## 1. Behavior, not implementation

- [ ] **A-TST-010** Tests assert on observable outcomes (return value, stored state, emitted event), not
  internal calls or private structure.
  *Check:* Grep the assertions for `toHaveBeenCalledWith` on internal collaborators / private-field pokes; a
  clean refactor that keeps behavior should keep these green. *ID:* T-001.

- [ ] **A-TST-011** A "don't test what you don't own" check — tests don't assert Firebase/Stripe/Flutter/runtime
  behavior, only *your* logic and *your* use of them.
  *Check:* Look for tests verifying the SDK itself; a thin contract test of *your* integration point is fine.
  *ID:* T-003 (pair T-031).

- [ ] **A-TST-012** Each test pins **one** behavior — a failure names one cause.
  *Check:* Spot 15-assertion mega-tests covering unrelated facets; a few related facets of *one* outcome is OK.
  *ID:* T-004.

- [ ] **A-TST-013** Test names state the behavior as a sentence.
  *Check:* No `test1`/`it works`; names read like `chargesNothingWhenCartIsEmpty`. *ID:* T-008.

- [ ] **A-TST-014** Arrange–Act–Assert is readable top to bottom.
  *Check:* Setup → one action → assertion; test code gets the same readability bar (route style nits to
  **Lens**). *ID:* T-007.

---

## 2. The right level

- [ ] **A-TST-020** Pure logic is unit-tested, not pushed up into integration/E2E.
  *Check:* Price/validation/policy math has fast unit tests with no IO; it is **not** only exercised via an E2E.
  *ID:* T-020 / T-023.

- [ ] **A-TST-021** Seams are integration-tested, not faked away.
  *Check:* Cloud Function ↔ Firestore, Security Rules, DB queries run against the **emulator** / a real test DB
  — not a hand-mocked Firestore. *ID:* T-021.

- [ ] **A-TST-022** E2E is reserved for the few must-work journeys; no logic coverage lives in E2E.
  *Check:* Count the E2E tests — a handful over top-value flows (sign-up → book → pay), not the inverted
  pyramid. *ID:* T-022.

- [ ] **A-TST-023** Trivial glue is **not** tested for the sake of it.
  *Check:* No unit test wrapping a one-line passthrough/getter/config; a test here is ceremony. *ID:* T-023.

- [ ] **A-TST-024** Flutter: the right test *kind* per behavior. *(Suppress off Flutter.)*
  *Check:* Logic/view-models are unit-tested; UI behavior is widget-tested; golden tests are used sparingly for
  pixel-critical UI only. *ID:* T-024.

---

## 3. Determinism

- [ ] **A-TST-030** No dependence on wall-clock, random seed, network, or ordering.
  *Check:* Grep for `Date.now()`/`DateTime.now()`/`Math.random()`/real URLs inside tests; the clock is injected,
  randomness seeded, network faked. *ID:* T-005.

- [ ] **A-TST-031** Tests are independent and order-free.
  *Check:* Run with shuffled/seeded order (`--shuffle`/`--test-randomize-ordering-seed`); no test depends on
  another or on shared *mutable* state. *ID:* T-006.

- [ ] **A-TST-032** No `sleep`/arbitrary-retry papering over a race.
  *Check:* Grep for `sleep`/`setTimeout`-in-test/`Future.delayed` used to "stabilize"; that hides a flake —
  fix the root (`workflows/fix-flaky-suite.md`). *ID:* T-005.

---

## 4. Test doubles

- [ ] **A-TST-040** The lightest double that works is used (real/emulator → fake → stub → mock).
  *Check:* Mocks are the last resort, not the default; the emulator/test-mode is preferred at real seams.
  *ID:* T-030.

- [ ] **A-TST-041** Third-party SDKs are not mocked directly — wrapped behind a port and faked.
  *Check:* No `jest.mock('stripe')`/`mockFirestore` at the SDK boundary; a small interface (port, Cairn R-006)
  is faked instead. *ID:* T-031.

- [ ] **A-TST-042** The unit isn't over-mocked into testing its mocks.
  *Check:* If every collaborator is mocked, the test proves nothing — mock the boundary, use real collaborators
  inside. *ID:* T-032.

- [ ] **A-TST-043** Firebase: the emulator is used over a hand-mocked DB. *(Suppress off Firebase.)*
  *Check:* Firestore/Auth/Functions tests run on the local emulator suite, exercising real query/rule
  semantics. *ID:* T-033.

- [ ] **A-TST-044** Stripe: test mode + **signed** webhook fixtures exercise the real verification path.
  *(Suppress with no Stripe.)*
  *Check:* The webhook test posts a **signed** event and proves the handler verifies it and **rejects a
  forged/unsigned** one — not an unsigned body that skips the control. *ID:* T-034 / T-025.

---

## 5. Coverage of critical paths

- [ ] **A-TST-050** Error and unhappy paths are tested, not just the happy path.
  *Check:* Throws, rejects, validation failures, permission-denied each have a test on money/auth/validation
  code. *ID:* T-009.

- [ ] **A-TST-051** Boundaries and equivalence classes are hit (empty, zero, negative, max, off-by-one).
  *Check:* Numeric/validation logic tests the edges and one representative per class — not 1,000 fuzzed values.
  *ID:* T-010.

- [ ] **A-TST-052** Coverage is read as a tool, not a target — the **critical** paths are covered.
  *Check:* Run `scripts/coverage_gaps.py`; confirm money/auth/validation files are above threshold and **don't**
  celebrate a high global %. *ID:* T-040 / T-041 / T-043.

- [ ] **A-TST-053** High-value logic's assertions actually *assert* (consider mutation testing).
  *Check:* For pricing/auth, sanity-check that flipping a constant breaks a test; a covered-but-not-asserted
  line is a false signal. *ID:* T-042.

---

## 6. Regression tests

- [ ] **A-TST-060** Every fixed bug has a failing-first regression test.
  *Check:* For each recent bug fix (and each **Bastion** finding), find the test that reproduced it red and now
  passes; no fix without a guard. *ID:* T-051.

- [ ] **A-TST-061** New non-trivial logic was driven RED → GREEN where TDD helped.
  *Check:* The test was shown failing before the code existed (intent pinned, the test *can* fail); skip this
  for spikes/glue. *ID:* T-050.

- [ ] **A-TST-062** A money/auth regression test's *pinned behavior* was human-approved.
  *Check:* Confirm a human signed off on the behavior the test enshrines — a test locking in wrong money math is
  worse than none. *ID:* T-051 (Forge DNA §3.5).

---

## 7. Suite health & honesty

- [ ] **A-TST-070** No silently skipped/disabled tests; each `skip`/`xfail`/`todo` carries a reason + owner.
  *Check:* Grep `\.skip|xfail|todo|\.only`; `.only` left in is an accidental-coverage hole. *ID:* T-053.

- [ ] **A-TST-071** The suite is green and fast enough to actually be run.
  *Check:* Run it; a red main or a suite so slow it gets skipped is a finding, not a pass. *ID:* T-052.

---

## Sign-off — the honest part

- [ ] Every "tested"/"covered" claim is backed by **shown output** (real green run, the coverage-gaps report),
  never asserted (`../FORGE_DNA.md` §3.3).
- [ ] Items that are really **structure** (untestable tangle) routed to **Cairn**, **test-code style** to
  **Lens**, **security severity** to **Bastion**, the **CI gate** to **Relay** — not re-decided here.
- [ ] The honesty line is stated: what these tests prove (the behaviors under test), what they don't (the
  absence of all bugs / safety), and what still needs a human or a sibling skill.

> **A ticked box is not proof of correctness.** It records that *the tests look right here, now*. Green proves
> *behavior under test*, never that the code is correct or safe (`SKILL.md` → Honesty Contract). Re-review after
> every change to the money, auth, or validation paths.
