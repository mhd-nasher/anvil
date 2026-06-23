# Mode B — Add Tests to Untested Code (build a safety net)

> For an existing, untested area that needs a net **before** anyone changes it. The mindset is the opposite of
> Mode A: you are not specifying *intended* behavior, you are **pinning the behavior that exists right now**,
> warts and all, so a future change can't silently break it. The discipline word is **characterization**: tests
> that describe what the code *does today*, not what it *should* do.
>
> Anvil owns *testing only*. Adding a net does **not** license refactoring the code (that's **Cairn**/**Lens**)
> or "fixing" behavior while you wrap it. If a characterization test reveals a genuine bug, you route it — fix
> + regression test (T-051) — and route structural rot to **Cairn**, security findings to **Bastion**.

## Step 0: Discovery (MANDATORY — never skip)

```
[███░░░░░░░░░░░░░░░░░░] 14% — Step 0/6: Detect stack, runner, structure, budget
```

1. **Detect the stack & test runner** and load the matching `reference/stack-test-profiles.md` profile
   (APPLY/SUPPRESS). On Firebase, the emulator is your friend (T-033); off it, SUPPRESS emulator advice.
2. **Read Cairn's structure & complexity budget** (Forge DNA §5). A legacy net for a solo MVP is *thin and
   targeted*; for a long-lived/regulated module it's broader. Honor the same budget — don't gold-plate a net.
3. **Map the surface and rank it.** Find the **money/auth/validation** paths in this untested code — they get
   the net **first** (T-002). Cosmetic/glue code may rationally get **no** net at all.
4. **Gauge the user's level.** Beginner → `guided-testing-for-beginners.md`. Else continue.

> **The Right-Level Law for legacy: don't boil the ocean.** You will *not* reach 80% on a 10k-line legacy
> module, and chasing that is over-testing. Pin the critical paths, leave a note on the rest, move on.

---

## Step 1: Write characterization tests to pin current behavior

```
[██████░░░░░░░░░░░░░░░] 28% — Step 1/6: Pinning what the code does today
```

A **characterization test** runs the existing code and asserts on **whatever it actually returns** — even if
that looks wrong. Its job is to make change *visible*, not to judge correctness yet.

```ts
// Run the existing function, observe the real output, assert that.
it("characterization: computeTotal currently returns X for these inputs", () => {
  // Arrange — realistic inputs
  const result = computeTotal(5000, 2, 0);
  // Act + Assert — assert the OBSERVED value, even if you suspect it's wrong
  expect(result).toBe(10000); // ← whatever it really is today
});
```

If the output is large/opaque, snapshot it once, eyeball it, and lock it. The point: now any change that alters
this output **fails a test instead of slipping into production**. Keep them behavior-level (T-001) so a later
clean refactor stays green.

> **If a characterization test surprises you** — the output looks like a bug — **do not change the code here**
> (Step 5). First pin the *current* behavior (so the change is visible), then route the suspected bug.

**Output:** characterization tests over the critical-path functions, all green against current behavior.

---

## Step 2: Find the seams so the code can be tested at all

```
[█████████░░░░░░░░░░░░] 42% — Step 2/6: Finding the seams
```

Legacy code is often untestable because logic is welded to Stripe/Firebase calls. A **seam** is a place you can
substitute a test double without rewriting the logic. Find them — and **don't mock what you don't own** (T-031):
wrap the third-party SDK behind a small interface (a *port*, Cairn R-006) and fake *that*.

```ts
// Instead of mocking the Stripe SDK directly (brittle, T-031),
// introduce a tiny port the legacy logic can call, and fake it in tests.
interface PaymentCharger { charge(amountPence: number, ref: string): Promise<string>; }
// Production wires the real Stripe adapter; the test passes an in-memory fake.
```

Prefer the lightest double that works (T-030): real (emulator) → fake → stub → mock, reaching for a mock last.
A test that mocks *everything* tests the mocks, not the code (T-032).

> **Seam-finding can hit a wall:** if the only way to test the logic is to *extract* it from the plumbing, that
> extraction is a **structural** change — it's **Cairn's** call (R-037), proposed and human-approved, not
> something you do silently mid-net. Pin what you can at the seam now; flag the extraction to Cairn.

**Output:** the list of seams + the ports introduced (each justified: it has a fake for tests, T-031).

---

## Step 3: Cover the critical paths first — emulator for Firestore

```
[████████████░░░░░░░░] 57% — Step 3/6: Covering money/auth at the seam
```

Spend the net where a bug hurts (T-002), and test the seam with the **real thing**:

- **Firestore / Cloud Functions** → run against the **Firebase emulator** (T-033), not a hand-mock. The
  emulator exercises real query and Security-Rules semantics; a mock drifts. Prove the authz behavior an
  attacker would target — owner allowed, non-owner denied (backs **Bastion** B-SEC-016/017).
- **Stripe** → test mode + **signed** webhook fixtures (T-034); prove the verification path runs and a forged
  event is rejected (backs **Bastion** B-SEC-060/062).
- **Pure logic underneath** → pull it into unit tests as seams allow (T-020).

**Output:** integration tests (emulator/test-mode) over the critical paths, with real output.

---

## Step 4: Don't boil the ocean — net the high-value, note the rest

```
[██████████████████░░] 85% — Step 4/6: Right-sizing the net
```

Apply the **Right-Level Law** hard here. A 100%-coverage legacy net is a fantasy and chasing it is the
over-testing trap (T-040/T-041). Instead:

- Run `scripts/coverage_gaps.py` and confirm only that the **critical** files are above threshold (T-043) —
  ignore the global %, which will be low and *that's fine* for legacy.
- For everything else, write a short note in the test plan: "untested by design for now — low-value display
  code; revisit if it gains a decision."
- A skipped/known-gap area is **visible debt** (T-053): name it with a reason and an owner, never a silent hole.

**Output:** a coverage-gaps report green on critical files + a one-paragraph "what we deliberately left untested
and why."

---

## Step 5: Route real bugs and structural rot — don't fix them here

```
[████████████████████] 100% — Step 6/6: Routing, not fixing
```

Adding a net **surfaces** problems; it is not the place to fix them. Route each cleanly:

- **A real behavior bug** (a characterization test exposed wrong money math, a missing auth check): write the
  **failing regression test** that reproduces it (T-051), then propose the fix — and for money/auth code, the
  **human approves** the corrected behavior (Forge DNA §3.5). Pinning the *wrong* behavior permanently is worse
  than no test.
- **A security finding** (the legacy handler trusts a client amount, no signature check): that's **Bastion's**
  call on severity and the exploit; Anvil supplies the regression test that proves the fix (T-051).
- **Structural rot** (logic so tangled it can't be tested without extraction): that's **Cairn** (R-037).
- **Pure style/complexity** (the function is unreadable but correct): that's **Lens** — don't churn working
  code to test it.

**Final deliverable:**
1. Characterization + integration tests pinning today's critical-path behavior, with **real output**.
2. The seams/ports introduced, each justified.
3. A coverage-gaps report green on critical files + the honest "left untested" note.
4. **The honesty line:** the net proves *what the code does now on the paths we pinned* — it does **not** bless
   the behavior as correct or secure. Bugs found are **routed** (regression test + human approval), not silently
   fixed; structure → Cairn, security → Bastion, the CI gate → Relay.
