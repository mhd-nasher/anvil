# Pre-Merge Test Gate ✅

> The **short** gate a change must clear before it merges — the testing half of "ready to ship." It is
> deliberately small: a handful of must-pass items, each with a stable code (`A-GATE-###`), a concrete
> `*Check:*`, and the `*ID:*` it maps to in `reference/checks.md`. This is the inverse of the long
> `test-review.md` audit — here you confirm the **non-negotiables**, not review every test.
>
> **Run Step 0 first** (`SKILL.md` → Discovery): detect the stack and load its profile so the Firebase/Stripe/
> Flutter items are applied or suppressed correctly. Every item obeys the **Right-Level Law** and the
> No-False-Alarm Law (`../FORGE_DNA.md` §3.2) — the gate does not demand a test the change didn't warrant.
>
> **Relay runs this as a CI stage** (Forge DNA §4): Anvil **owns** these checks; **Relay** owns the pipeline
> that enforces them and the deploy gate they feed (`D-###`). Anvil supplies the evidence; Relay blocks the
> merge/deploy on it. Don't bake deploy logic into tests.

---

## The gate (all must pass to merge)

- [ ] **A-GATE-001** The changed/added **critical paths are tested** — money math, auth/authz, validation, and
  any new state transition.
  *Check:* For each money/auth line the diff touches, point at the test that exercises it (unit for logic,
  emulator for the seam, signed-fixture for the webhook). No critical path ships untested. *ID:* T-002 / T-021.

- [ ] **A-GATE-002** **The suite is green** — and the run output is shown, not asserted.
  *Check:* Paste the real run: `npm test` / `flutter test` / the emulator suite — all passing. "It passes
  locally" without output does not clear the gate. *ID:* T-052 (evidence: `../FORGE_DNA.md` §3.3).

- [ ] **A-GATE-003** **No silent skips** — every `skip`/`xfail`/`todo`/`.only` in the diff has a reason + owner,
  or is removed.
  *Check:* `git diff` for `\.skip|xfail|todo|\.only`; a left-in `.only` silently narrows the run and is a
  blocker. *ID:* T-053.

- [ ] **A-GATE-004** **Each fixed bug has a failing-first regression test** that now passes.
  *Check:* For every "fix" in the change (including any **Bastion** finding), find the test that reproduced it
  red; the fix turns it green. No fix merges without its guard. *ID:* T-051.

- [ ] **A-GATE-005** **No new flake** — added/changed tests are deterministic.
  *Check:* Re-run the new tests with shuffled/seeded order a few times, all green; no `Date.now()`/`Math.random()`/
  real-network/`sleep`-to-stabilize inside them. *ID:* T-005 / T-006.

- [ ] **A-GATE-006** **Coverage gate is on critical paths, not a global %.**
  *Check:* Run `scripts/coverage_gaps.py <report> --threshold <n>`; it must exit `0` (no **critical** file below
  threshold). A dip in the *global* percentage is **not** a blocker; an untested money/auth file **is**.
  *ID:* T-043 / T-041.

- [ ] **A-GATE-007** **Money/auth regression tests pinned human-approved behavior.** *(Applies when the diff
  touches money/auth; else suppress.)*
  *Check:* Confirm a human signed off on the behavior any new money/auth test enshrines — a test locking in
  wrong payout/commission math is worse than no test. *ID:* T-051 (Forge DNA §3.5).

- [ ] **A-GATE-008** **Stack-seam controls are actually exercised.** *(Apply per Step 0 profile; suppress what
  the stack lacks.)*
  *Check:* Firebase — the emulator ran in this suite (T-033); Stripe — a **signed** webhook fixture proved the
  verification path and rejected a forged event (T-034); Flutter — the right test kind per behavior (T-024).
  *ID:* T-033 / T-034 / T-024.

---

## Fast-fail summary (paste into the PR)

```
PRE-MERGE TEST GATE — <branch> @ <sha>
  A-GATE-001 critical paths tested ........ PASS   (payments.test.ts, authorize.test.ts)
  A-GATE-002 suite green (output shown) .... PASS   (142 passed, 0 failed)
  A-GATE-003 no silent skips ............... PASS   (0 .skip/.only in diff)
  A-GATE-004 regression test per bug ....... PASS   (ISSUE-204 → negative-total.test.ts)
  A-GATE-005 no new flake .................. PASS   (50× shuffled, green)
  A-GATE-006 critical-path coverage ........ PASS   (coverage_gaps.py exit 0)
  A-GATE-007 money/auth behavior approved .. PASS   (reviewed by @nasher)
  A-GATE-008 stack-seam controls run ....... PASS   (emulator + signed webhook)
  → GATE: PASS — clears the testing gate. Relay owns the deploy decision.
```

## The honest part

- A **PASS** here means *the testing non-negotiables are met for this change* — **not** that the change is
  correct, secure, or complete. Green proves *behavior under test* only (`SKILL.md` → Honesty Contract).
- This gate covers **testing**. It does **not** cover security severity (**Bastion**), code quality (**Lens**),
  or structure (**Cairn**) — those are their own gates. A money/auth change should clear Bastion's review too.
- **Relay** turns this checklist into a CI stage and a deploy gate (`D-###`). A red gate blocks the merge;
  Anvil's job is to make the evidence above real, not to decide the deploy.
