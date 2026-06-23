# Mode C — Fix a Flaky / Failing Suite (make the suite trustworthy again)

> For a suite that is **red, slow, or non-deterministic** — passes sometimes, fails other times, for no code
> change. A flaky suite is worse than no suite: it trains the team to ignore red, and a flake in CI blocks
> **every** deploy (T-052). The job is to diagnose the *cause class*, fix it at the root, and de-quarantine
> only with evidence — **never** silently skip a test to go green (T-053).
>
> Anvil owns *testing only*. A flake caused by a real race in the *product* code is a genuine bug, not a test
> problem — write the regression test (T-051) and route the fix; structure → **Cairn**, severity → **Bastion**,
> and the CI flake-gate → **Relay**.

## Step 0: Discovery (MANDATORY — never skip)

```
[███░░░░░░░░░░░░░░░░░░] 14% — Step 0/6: Detect stack, runner, structure, budget
```

1. **Detect the stack & test runner** and load `reference/stack-test-profiles.md`. Know how *your* runner
   surfaces flakes: Jest/Vitest `--runInBand` vs parallel, seedable order (`--shuffle`/`--seed`),
   `flutter test --concurrency`, Playwright retries. Different runners hide different flake classes.
2. **Read Cairn's structure & complexity budget** — it bounds how much harness you should build to stabilize
   (don't construct an elaborate test-infra for a tiny project).
3. **Map which failures sit on the critical path.** A flake on a **money/auth** test (T-002) is **P0** — it
   blocks every deploy and hides real regressions; triage it first.
4. **Gauge the user's level.** Beginner → `guided-testing-for-beginners.md`. Else continue.

---

## Step 1: Reproduce — make the flake show up on demand

```
[██████░░░░░░░░░░░░░░░] 28% — Step 1/6: Reproducing the flake
```

You cannot fix what you can't reproduce. Force it to surface (`reference/flaky-tests.md`):

- **Run it many times:** `for i in $(seq 50); do npm test -- <file> || break; done` (or `--repeat-each` /
  `--retries 0`). Intermittent red within N runs = confirmed flake.
- **Vary the order:** run with shuffled/seeded order (`--shuffle`, `--seed=<n>`, `flutter test --test-randomize-ordering-seed`).
  If it only fails in some orders → it's **order/shared-state** (Step 2).
- **Vary timing/parallelism:** run serially vs parallel; under load. If serial passes and parallel fails →
  **concurrency/shared-state**.
- **Capture the failing seed/order/timestamp** — that's your repro recipe and your later proof of the fix.

> If it **won't** reproduce after a serious effort, **quarantine it** (Step 5) with the evidence so far and the
> repro attempts — do not delete it and do not pretend it's fixed (T-053).

**Output:** a deterministic-ish repro recipe (command + seed/order) that makes the flake appear.

---

## Step 2: Quarantine — stop it blocking everyone, visibly

```
[█████████░░░░░░░░░░░░] 42% — Step 2/6: Quarantining (visibly, never silently)
```

A red flake on main is an emergency that stalls every deploy (T-052). Take it off the blocking path **without
hiding it** (T-053):

- Move it to a `@flaky`/`quarantine` group that runs but **does not fail the build**, OR mark it skipped
  **with a reason and an owner**: `it.skip("flaky — ORDER-DEP, see ISSUE-123, owner @nasher", ...)`.
- File the tracking issue *now*. A quarantine with no ticket rots into a permanent blind spot.
- **Never** `.skip` it silently to turn CI green and walk away — that's the exact anti-pattern T-053 forbids,
  and it's a dishonesty the honesty line must call out.

> **Relay's flake-gate** (Forge DNA §4): the *policy* of "quarantined tests don't block deploy but are reported"
> lives in **Relay's** pipeline config, not in app code. Anvil quarantines the test; Relay owns the gate.

**Output:** the flake quarantined visibly + a tracking issue, build unblocked, nothing hidden.

---

## Step 3: Classify the cause

```
[████████████░░░░░░░░] 57% — Step 3/6: Classifying the root cause
```

Almost every flake is one of five classes. Match the repro behavior from Step 1 to a class — this is the whole
diagnosis (T-005/T-006):

| Class | Tell-tale | Root cause |
|-------|-----------|------------|
| **Time** | fails near midnight / month-end / DST; uses `Date.now()`/`DateTime.now()` | test depends on wall-clock |
| **Order** | fails only in some shuffle seeds | a test leaks state another test reads (T-006) |
| **Shared state** | passes alone, fails in the suite | global/singleton, shared DB doc, module-level cache |
| **Network** | fails on slow/offline CI; hits a real URL | a real network/3rd-party call in a test (T-003/T-031) |
| **Concurrency** | passes serial, fails parallel | a race in the test *or* the product code |

> **The fork that matters:** is the race in the **test** or in the **product code**? If two parallel test runs
> corrupt shared state, that's a *test* fix. If the *product* code has a real data race a retry can trigger,
> that's a **genuine bug** — write the failing regression test (T-051) and route the fix (money path → propose +
> human-approve, Forge DNA §3.5).

**Output:** the cause class for each flaky test, and the test-vs-product-bug verdict.

---

## Step 4: Fix at the root

```
[███████████████░░░░░] 71% — Step 4/6: Fixing the root cause
```

Fix the **class**, not the symptom. Never "fix" a flake by adding `sleep`/retries — that hides it (T-005):

- **Time** → **inject the clock.** Pass a `now()` provider (or freeze time with the runner's fake timers /
  `clock.fake()` / `withClock`) so the test is deterministic. The product code shouldn't read `Date.now()`
  directly either — that's a testability seam (Cairn R-038).
- **Order** → **isolate.** Each test sets up and tears down its own world; remove the cross-test dependency
  (T-006). Reset shared modules in `beforeEach`.
- **Shared state** → **give each test its own.** Fresh emulator data per test (clear collections in
  `beforeEach`), fresh singletons, no module-level mutable cache. On Firebase, the **emulator** with per-test
  clears beats a shared real DB (T-033).
- **Network** → **don't call the network in a test** (T-003). Wrap the dependency behind a port (T-031) and
  fake it; use the **emulator** / **Stripe test mode with signed fixtures** at the real seam (T-033/T-034).
- **Concurrency** → **seed and serialize the nondeterminism.** Seed any RNG (T-005); make the race
  impossible in the test setup. If it's a *product* race, that's the regression-test-and-fix path (T-051).

**Output:** the root-cause fix per test, with the deterministic mechanism named (injected clock, seed,
isolation, emulator).

---

## Step 5: De-quarantine with evidence (or keep it skipped, honestly)

```
[██████████████████░░] 85% — Step 5/6: De-quarantining with proof
```

A test comes **back** onto the blocking path only with **evidence** it's now deterministic (Forge DNA §3.3):

- Re-run the original repro recipe (the captured seed/order) **many times, all green**:

```
$ for i in $(seq 200); do npm test -- payments.flake.test.ts --seed=42 || { echo "FLAKE @ $i"; break; }; done
 ✓ 200/200 green — payments.flake.test.ts (seed=42, parallel)
```

- Move it out of quarantine, close the tracking issue, note the fix in the commit/PR.
- **If you couldn't fix it**, it stays quarantined **with the reason and owner** (T-053) — report that plainly
  in the honesty line. A still-skipped test is visible debt, never a silent pass.

**Output:** the green repro evidence + the test back on the blocking path, or an honest "still quarantined,
owner X, reason Y."

---

## Step 6: Keep the suite green and fast

```
[████████████████████] 100% — Step 6/6: Trustworthy and fast again
```

- **Speed is a flake-prevention tool** (T-052): a slow suite gets skipped and rots. If fixing flakes also sped
  the suite (fewer real network calls, the emulator over real services), say so.
- **No silent skips remain** (T-053): every remaining `skip`/`todo` has a reason + owner; report the list.
- **Hand the policy to Relay** (Forge DNA §4): the *rule* "a flake count over N blocks the release" is Relay's
  pipeline gate, not Anvil's. Anvil makes the tests deterministic; Relay enforces the flake budget in CI.

**Final deliverable:**
1. The cause class + root-cause fix per flaky test.
2. The **real green repro evidence** (the once-flaky test, now N/N green on the captured seed/order).
3. The honest skip ledger — anything still quarantined, with reason + owner.
4. **The honesty line:** which flakes are *fixed at the root* (with evidence) vs *quarantined*; any flake that
   was actually a **product bug** is named and routed (regression test + human approval for money/auth);
   structure → Cairn, security → Bastion, the flake-gate → Relay.
