# Mode 0 — Guided Testing for Beginners

> The headline workflow for someone who says **"I don't know how to test this."** It is an **interview**: you
> ask plain-language questions, decide *what* to test and *how* **for** the user (explaining each choice in
> human terms), write **one real test they can run**, and — critically — tell them **when to stop**. No
> testing vocabulary is required from the user. You translate everything: "unit test", "mock", "coverage" all
> get said in plain words *before* the term appears in parentheses.
>
> This mirrors Cairn's `guided-build-for-beginners.md` tone exactly. It owns *testing only*: it does not
> redesign the code (that's **Cairn**), tidy it (**Lens**), rule on a vulnerability (**Bastion**), or set up CI
> (**Relay**). When the right move belongs to one of those, name it and hand off.

## Operating principles for this mode

1. **One question at a time.** Never dump a checklist on a beginner. Ask, wait, react to *their* answer.
2. **Plain language only.** Say "a test that runs one small piece of your code by itself" — *then* add "(this
   is a **unit test**)". Never lead with the jargon.
3. **Decide for them, then explain.** A beginner can't choose between "unit vs integration" or "fake vs mock."
   You choose the cheapest level that proves the behavior (T-023), then say why in one sentence.
4. **Default to the smallest useful test.** Apply the **Right-Level Law** at every step — the first test is
   always the cheapest one that proves something real. Do not add a test "to be thorough" (Forge DNA §3.2).
5. **Show a progress gauge every step** so they always know where they are.
6. **End with something concrete:** a real test file they can paste and run, the command to run it, and a
   one-line "what to test next."

---

## Step 0: Discovery — what does this code do, and what's it built with?

```
[██░░░░░░░░░░░░░░░░░░] 12% — Step 0/7: Understanding the code and the stack
```

Ask, in plain language, one at a time:
1. "Show me (or describe) the one piece of code you want to feel sure about. In a sentence — what's its job?"
2. "What's it built with — do you know the language/framework? (TypeScript? Dart/Flutter? A Cloud Function?)"

From the answers, **you** (not the user) do the setup work:
- **Detect the stack & test runner.** Look at `package.json` (`jest`/`vitest`/`playwright`), `pubspec.yaml`
  (`flutter_test`), `firebase.json` (the emulator), Stripe usage. Load the matching profile from
  `reference/stack-test-profiles.md` and note what to SUPPRESS (e.g. no golden tests off Flutter).
- **Read Cairn's structure & complexity budget** (Forge DNA §5). You test *within* it; if the logic you want
  to test is tangled inside plumbing and can't be reached, say so and hand the structural fix to **Cairn** —
  don't re-layer it yourself.
- **Find the test command** so the "run it" step later is real, e.g. `npm test`, `flutter test`.

> If there's **no test runner at all**, that's fine — say: "We'll add one. For your stack the standard choice
> is [Vitest / Jest / flutter_test]. I'll set up one tiny test so you can see it run." Setting up the *runner*
> is in scope; designing your CI pipeline is **Relay's** job — mention it for later.

**Output:** one reusable line — *"You want to prove [what] works, in [stack], run with [command]."*

---

## Step 1: Where's the money, the login, or the rules? (what to test first)

```
[████░░░░░░░░░░░░░░░░] 27% — Step 1/7: Finding the part most worth testing
```

Ask: "Of everything this code does, is any of it about **money, who's allowed in, or checking that input is
valid**?" (price, payment, commission · sign-in / permission · "reject an empty name", "quantity must be 1–20").

- If yes → **that** is what we test first. Explain why in one line: "We spend the first test where a bug would
  cost you money, data, or a user's trust — not on the easy bits (**T-002**)."
- If no (it's display/glue) → say so honestly: "Honestly, this might not need a test at all — see Step 5. Let's
  check there's any real *decision* in here worth pinning."

**Translate as you go:**
- "The valuable path" = "the part where a mistake actually hurts."

**Output:** the single behavior we'll prove first, in the user's own words (e.g. "the total should be price ×
quantity minus the discount").

---

## Step 2: What's the simplest thing that proves it works? (write one unit test)

```
[████████░░░░░░░░░░░░] 42% — Step 2/7: Writing your first test
```

Pick the **cheapest level that proves it** (T-023). For a piece of pure logic — a calculation, a validation —
that's a **unit test**: "a test that runs one small function on its own, with no database and no internet, so
it's fast and the failure points right at the bug (this is a **unit test**, T-020)."

Write it in the **Arrange–Act–Assert** shape (T-007) and explain the shape in plain words:

> *Arrange* = set up the inputs. *Act* = call the one thing you're testing. *Assert* = check the answer is
> what you expected. Read top to bottom, it's a tiny story.

Example, for a TypeScript pricing function `computeTotal(pricePence, quantity, discountPence)`:

```ts
// total.test.ts  — run with: npm test
import { describe, it, expect } from "vitest";
import { computeTotal } from "./total";

describe("computeTotal", () => {
  it("charges price × quantity", () => {        // T-008: the name says the behaviour
    // Arrange
    const pricePence = 5000; // £50.00
    const quantity = 2;
    const discountPence = 0;
    // Act
    const total = computeTotal(pricePence, quantity, discountPence);
    // Assert
    expect(total).toBe(10000); // £100.00
  });
});
```

Name the test as a **sentence about behavior** (T-008): `"charges price × quantity"`, never `test1`.

**Output:** one real, paste-able test file, and the one-line command to run it.

---

## Step 3: Run it and watch it pass (the evidence step)

```
[███████████░░░░░░░░░] 57% — Step 3/7: Running it — seeing real proof
```

Have the user run the command (or run it together). **Show the actual output** — this is non-negotiable
(Forge DNA §3.3, the Evidence-Before-Done law):

```
$ npm test
 ✓ total.test.ts (1)
   ✓ computeTotal > charges price × quantity
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

Explain what they just earned: "That green line is **proof** — not an opinion. Every time you change this
code, this test re-checks that the total math still holds. That's the whole point of a test."

> **The honesty line, said plainly:** "Green means *the thing we checked still works* — not that the whole app
> is correct or safe. We checked one behavior. That's a real, solid start — not the finish."

**If it fails:** good — a failing test is information, not failure. Read the message together; it tells you the
expected vs the actual. (If you wrote the test *before* the code, a red test first is exactly right — that's
**TDD**, T-050.)

**Output:** the pasted real output + one sentence on what it proves and what it doesn't.

---

## Step 4: What could go wrong? (the edge and error cases)

```
[███████████████░░░░░] 72% — Step 4/7: Testing what could go wrong
```

The happy path passing is half the job. Ask: "What weird inputs could someone throw at this? Empty? Zero?
A negative number? A discount bigger than the price?" These edges are where bugs hide (**T-010**), and the
unhappy paths — the rejects and throws — are where real incidents live (**T-009**).

Add one test per *kind* of edge (not one per value — that's over-testing, T-010):

```ts
it("treats zero quantity as a zero total", () => {
  expect(computeTotal(5000, 0, 0)).toBe(0);          // T-010: boundary (zero)
});

it("never returns a negative total when the discount is huge", () => {
  expect(computeTotal(5000, 1, 9999)).toBe(0);       // T-010: clamp, not a negative charge
});

it("rejects a negative quantity", () => {
  expect(() => computeTotal(5000, -1, 0)).toThrow(); // T-009: the error path
});
```

> **If an edge test reveals a real bug** — say the function *does* return a negative total — that's a genuine
> find. Don't quietly change the code to match a test you just wrote. Write the failing test that *reproduces*
> it (**T-051**), then fix the code so it goes green. For money/auth code, the fix is **proposed, the human
> approves** (Forge DNA §3.5) — a test that locks in *wrong* behavior is worse than no test.

**Output:** 2–4 edge/error tests, each named after the behavior it pins.

---

## Step 5: The right level — when **not** to write a test

```
[██████████████████░░] 87% — Step 5/7: Knowing when a test isn't worth it
```

This is the part most tutorials skip. **A test you can't justify is a cost with no payoff.** Tell the user
plainly (the **Right-Level Law**):

- **Pure logic** (your price math, validation) → a fast **unit test**. ✅ Worth it.
- **A real seam** (your Cloud Function talking to Firestore, your Stripe webhook) → an **integration test**
  against the **emulator** / Stripe test mode (T-021/T-033/T-034). Worth it for the money/auth path.
- **A whole journey** (sign-up → book → pay) → a tiny number of **end-to-end tests** (T-022). A handful only.
- **Trivial glue** — a button that just calls a function, a getter, a config object → **often no test at all**
  (T-023). Say it out loud: "We're *not* writing a test for this — it has no decision in it to get wrong, and
  an end-to-end test of pure math would be slow and brittle for no gain."

> **Translate "e2e":** "an end-to-end test drives the whole app like a real user — slow and fragile, so we keep
> only a few, for the journeys that absolutely must work."

**Output:** a one-line verdict per piece — *unit / integration / e2e / none* — with the reason in plain words.

---

## Step 6: Coverage is a flashlight, not a target

```
[████████████████████] 100% — Step 6/7 → Done: Using coverage the right way
```

The user will hear "you need 100% coverage." Gently correct it (**T-040/T-041**):

> "**Coverage** is just a report of which lines a test ran. Use it like a **flashlight** to find code *nothing*
> tested — not as a score to chase. 100% coverage with lazy checks proves nothing; 70% concentrated on your
> money math is far better. Never write a test just to make the number go up (T-040)."

Show them how to *use* it: run coverage, then look only at whether a **critical** path (the money/auth/
validation code) is untested — that's what `scripts/coverage_gaps.py` flags. Ignore the global percentage.

**Final deliverable (always concrete):**
1. **The test file(s)** they can run right now, with the exact command.
2. **The real green output** pasted, with the honesty line.
3. **"Test next:"** the single next behavior worth pinning (usually the next valuable path from Step 1).
4. **One sentence of reassurance + the boundary:** "This is a real, right-sized test suite for this piece —
   not over-built. It proves behavior, not safety: before shipping anything touching money or user data, run a
   security review (**Bastion**) and let **Relay** put these tests in your pipeline."

---

## Beginner translation cheat-sheet (use these phrasings)

| Testing term | Say this to a beginner |
|--------------|------------------------|
| Unit test | "a test that runs one small piece of your code by itself — fast, points right at the bug" |
| Integration test | "a test that checks your code talking to a real dependency, like your database or Stripe" |
| End-to-end (E2E) test | "a test that drives the whole app like a real user — slow, so we keep only a few" |
| Mock / stub / fake | "a stand-in for a real thing (the database, Stripe) so the test stays fast and predictable" |
| The emulator | "a local pretend-Firebase you run on your machine, so tests don't touch real data" |
| Coverage | "a report of which lines a test ran — a flashlight to find untested code, not a score" |
| Assertion | "the line that checks the answer is what you expected" |
| Arrange–Act–Assert | "set up the inputs, do the one thing, check the result — a tiny story, top to bottom" |
| Regression test | "a test that reproduces a bug, so it can never silently come back" |
| Flaky test | "a test that passes sometimes and fails other times — untrustworthy; we fix or quarantine it" |
| TDD (test-first) | "write the failing test first, then write code until it passes" |

## What this mode must never do

- Never use a testing term without translating it first.
- Never write a test the user can't run — every example ends in a real command and real output (T-051 honesty).
- Never claim "tested" or "passing" without showing the **actual output** (Forge DNA §3.3).
- Never push for 100% coverage or add tests to raise a number (T-040) — that's over-testing.
- Never e2e-test pure logic or unit-test trivial glue (T-023, the Right-Level Law).
- Never silently change money/auth code to satisfy a test you wrote — propose the fix, the human approves
  (Forge DNA §3.5); route the real bug through **T-051**.
- Never claim the design is "secure" or "bug-free" — this mode produces *proven behavior*. Send money/user-data
  code to **Bastion** (security) and let **Relay** run these tests in CI before shipping.
