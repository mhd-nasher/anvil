# Glossary

> This file defines Anvil's key testing terms in plain language, in Anvil's own framing. No vague industry
> hand-waving is substituted — each term is defined the way Anvil uses it, with the relevant check (`T-###`)
> cited where one applies. The plain-language layer means a beginner can read any entry and use it; the cited
> ID means an expert can trace it to the enforceable catalogue (`reference/checks.md`).

---

## A

**AAA (Arrange–Act–Assert)** — The three-part shape of a clear test: set up the world (*arrange*), perform the
one action under test (*act*), then check the outcome (*assert*). Readable top to bottom. A test is also
documentation, so this clarity is its second job. See also: SUT, assertion (T-007).

**Assertion** — The check at the heart of a test — `expect(x).toBe(y)`. A test with no assertion proves nothing,
even if it runs every line (it raises coverage without confidence — the central trap of T-040). The assertion is
what turns "the code ran" into "the code is right."

## B

**BDD (Behavior-Driven Development)** — A flavour of TDD that frames tests as readable behavior specifications
(*given… when… then…*). Same loop as TDD; the value is naming the behavior in the domain's words so the test
reads like a sentence about what the system should do. See also: TDD, happy path (T-008).

**Boundary value** — A value at the edge of a valid range — zero, negative, max, off-by-one, the discount that
makes a total negative. Edges are where logic breaks, so they get tested explicitly. See also: equivalence
class (T-010).

**Branch coverage** — The share of decision *branches* (each side of every `if`/`else`/`?:`) that a test suite
executed. More honest than line coverage: a line can read 100% covered while half its branches never ran. Read
it as "what did I forget to test," never as a score. See also: coverage, line coverage (T-041).

## C

**Contract test** — A test that pins the *shape and handling* of your integration with an external system — the
Stripe webhook signature, the event payload fields you read, an API response shape. It guards against silent
drift breaking a money flow. It tests *your* integration point (which you own), not the third party's behavior.
See also: seam, fixture (T-025, T-034).

**Coverage** — A measure of which code a test suite *executed* — not which behavior it *checked*. A tool to find
untested code (a flashlight), never a target to hit (a finish line). See also: line/branch/statement coverage,
mutation testing (T-040).

## E

**E2E (end-to-end) test** — A test that drives the whole system the way a user does — sign-up → book → pay →
confirm — through the real (or fully emulated) stack. Slow and brittle, so reserve it for the 2–5 journeys that
must never break; never push logic coverage into it. See also: test pyramid, smoke test (T-022).

**Emulator** — A local instance of a real platform (the Firebase Emulator Suite for Firestore/Auth/Functions)
run during tests instead of a hand-written mock. It exercises *real* query, index, and Security-Rule semantics,
so it catches bugs a mock can't. Always run against the emulator, never production. See also: integration test,
test double (T-033).

**Equivalence class** — A group of inputs the code treats the same way (all valid quantities, all negatives).
Testing one representative per class — plus the boundaries — proves the logic without fuzzing every value. See
also: boundary value (T-010).

## F

**Fake** — A test double with a *real working* implementation, just simpler — an in-memory order repository
behind your own interface. Lighter than the real thing, heavier (and more honest) than a mock. The preferred
double for a port you own. See also: port, test double (T-030, T-031).

**Fixture** — A fixed, known starting state a test sets up — seeded documents, a test customer, a sample Stripe
event. Shared *read-only* fixtures are fine; shared *mutable* state causes order-dependent flakes. See also:
flaky test, hermetic test (T-006).

**Flaky test** — A test that passes and fails on the *same* code, with no change between runs. It is the most
corrosive thing in a suite because it destroys trust — people start re-running instead of investigating, and a
real regression slips through behind "it's just flaky." Always caused by an uncontrolled dependency (time,
order, network, concurrency, shared state). See also: determinism, quarantine (T-005, T-052).

## G

**Golden test** — A test that compares rendered output against a saved "golden" reference image, pixel for pixel
(Flutter `matchesGoldenFile`). Costly and OS-fragile, so use it sparingly — only where exact pixels matter (a
branded badge, a chart) and a cheaper kind can't prove the behavior. See also: snapshot test, widget test
(T-024).

## H

**Happy path** — The main success scenario where everything goes right. Necessary but never sufficient: most
production incidents live on the *unhappy* paths (the throws, rejects, permission-denied) that nobody tested.
See also: unhappy path (T-009).

**Hermetic test** — A test that depends on nothing outside its own controlled inputs — no network, no real
clock, no shared global state, no leftover from another test. Hermetic tests are deterministic and order-free by
construction. See also: determinism, flaky test (T-005, T-006).

## I

**Idempotent test** — A test that produces the same result whether it runs once or many times, and leaves no
residue that affects the next run. Achieved by isolating state and clearing the emulator between tests. (Distinct
from idempotency *in the code under test*, e.g. a webhook processed once — which is itself a thing to test:
T-034.) See also: hermetic test (T-006).

**Integration test** — A test of a *seam*: where your code meets a real dependency — a Cloud Function against the
emulator, Firestore Rules with the rules-test SDK, a Next.js route handler with its data layer, a signed Stripe
webhook. The middle band of the pyramid, where most real bugs live. See also: seam, emulator (T-021).

## L

**Line coverage** — The share of executable *lines* a test suite ran. The weakest coverage metric: a line counts
as covered if *any* path touched it, even with no assertion and even if other branches through it never ran.
Prefer branch coverage. See also: branch coverage, coverage (T-041).

## M

**Mock** — A test double pre-programmed with *expectations* about how it will be called (which methods, in what
order). The heaviest double — it couples the test to internal call sequences, so it's the last resort, used only
when the *interaction itself* is the behavior. Never mock a third party you don't own. See also: stub, spy,
over-mocking (T-030, T-031, T-032).

**Mutation testing** — A technique that deliberately changes the code (flips `>` to `>=`, `+` to `-`, deletes a
line) and checks that *some test fails*. A surviving mutant exposes a test that *covers* a line but doesn't
*assert* on it — the real signal coverage only pretends to give. Target it at high-value logic; it's too
expensive to run everywhere. See also: coverage, assertion (T-042).

## P

**Port** — A small interface *you own* that wraps a third-party SDK (a `PaymentGateway` over Stripe). Your code
depends on the port; the real adapter and the test fake both implement it. This is how you avoid mocking what you
don't own. (The structural pattern is Cairn R-006.) See also: fake, test double (T-031).

**Property-based testing** — A technique that generates many inputs and checks a *property* that should always
hold (e.g. "payout + commission always equals the total"), rather than asserting on hand-picked examples. Strong
for invariants on money/validation logic; seed the generator so failures are reproducible. See also: invariant,
boundary value (T-010).

## Q

**Quarantine** — Moving a flaky test into a clearly-marked group that still *runs and reports* but doesn't block
the merge, while it's being fixed — with a reason, an owner, and a date attached. The honest alternative to
silently deleting or `.skip`-ing it, which throws away both the test and the signal. See also: flaky test,
skipped test (T-052, T-053).

## R

**Red-green-refactor** — The TDD loop: write a failing test (*red*), write the simplest code to pass it
(*green*), then clean up code and test with the suite staying green (*refactor*). Red-first proves the test can
actually fail; green-simplest stops over-building; refactor-last improves design under a safety net. See also:
TDD (T-050).

**Regression test** — A test that pins a behavior so a past bug stays dead. The rule: every bug (and every
Bastion finding) gets a *failing* regression test first — it reproduces the bug, fails, and the fix turns it
green. Non-negotiable. See also: TDD, red-green-refactor (T-051).

## S

**Seam** — A point where your code meets something else — a database, an external API, the framework. Seams are
where unit tests stub things out, so they're where integration tests earn their keep and where most real bugs
hide. See also: integration test, port (T-021).

**Smoke test** — A small, fast check that the system's most critical path works at all (the app boots, the
booking journey completes). The handful of E2E tests a deploy gates on. See also: E2E test (T-022, Relay D-*).

**Snapshot test** — A test that serializes output (a component's markup) and compares it to a saved snapshot.
Low-signal and brittle — it asserts *structure*, not behavior, and updates get rubber-stamped — so it's mostly
suppressed in favour of behavioral assertions. See also: golden test (T-001).

**Spy** — A test double that *records* how it was called so the test can inspect it afterward, without
pre-programming expectations like a mock. Use it to assert an *effect happened* at a real boundary (an email was
sent). Lighter than a mock. See also: mock, stub (T-030).

**Statement coverage** — The share of *statements* a suite executed; close to line coverage, and just as weak as
a confidence signal on its own. See also: line/branch coverage, coverage (T-041).

**Stub** — A test double that returns *canned answers* with no logic (`getPrice()` always returns `5000`). Use it
to feed a fixed input into the unit under test. Lighter than a fake, far lighter than a mock. See also: fake,
mock (T-030).

**SUT (System Under Test)** — The specific unit a given test is actually testing — the one function, class, or
widget whose behavior the assertions are about. Everything else in the test is setup, fixtures, or doubles.
Naming the SUT clearly is what keeps a test focused on one reason to fail. See also: AAA (T-004).

## T

**TDD (Test-Driven Development)** — Writing the failing test *before* the code, then the code to pass it. It
guarantees the test can fail and pins intent before implementation. Helps for real logic and every bug fix;
ceremony for exploratory spikes and trivial glue. See also: red-green-refactor, regression test (T-050).

**Test double** — Any stand-in for a real dependency in a test — fake, stub, spy, or mock, listed lightest to
heaviest. The craft is using the *lightest* one that does the job, because every double is a lie that drifts from
reality the heavier it gets. See also: fake, stub, spy, mock (T-030).

**Test pyramid** — The healthy shape of a suite: a wide base of fast unit tests, a thinner band of integration
tests at the seams, a few E2E tests over critical journeys. Wrong-way-up (mostly E2E) is the classic
anti-pattern — slow, flaky, and un-run. See also: unit/integration/E2E test (T-020–T-023).

**Test runner** — The tool that discovers, executes, and reports tests (Jest, Vitest, `flutter test`,
Playwright). It runs the suite; it doesn't decide *what* to test or *whether* the tests are meaningful — that's
Anvil's job. See also: AAA.

**Unhappy path** — A failure scenario: invalid input, a rejected payment, permission-denied, a thrown error. The
paths where most production bugs hide, so money/auth/validation code must test them, not just the happy path.
See also: happy path (T-009).

## U

**Unit test** — A fast, isolated test over a *pure* piece of logic with no IO — pricing, validation, a state
rule, a view-model. The base of the pyramid: fast feedback, precise failures, and the need for it pushes logic
out of the plumbing into testable shape. See also: test pyramid, integration test (T-020).

## W

**Widget test** — A Flutter test that mounts a real widget tree and pumps frames to check UI *behavior* — "an
empty address shows the error" — without a device. The app's integration level; cheaper and more reliable than a
golden or on-device test for most UI behavior. See also: golden test, integration test (T-024).

---

*~35 terms, defined in Anvil's framing with check IDs cited where they apply. Full enforceable catalogue:
`reference/checks.md`. Companion references: `test-pyramid.md`, `test-doubles.md`, `coverage-truth.md`,
`tdd-loop.md`, `flaky-tests.md`, `what-to-test.md`, `stack-test-profiles.md`.*
