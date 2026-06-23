# Worked Example: Flutter — Unit-Test the Logic, Widget-Test the Behavior

> A Flutter example that puts the **Right-Level Law** to work on the mobile stack (T-024): the price/quote
> logic is a **pure Dart unit test** (fast, no widgets, no Firebase), the booking button's *behavior* is a
> **widget test** (`flutter_test`), and we say explicitly **when a golden test is — and isn't — worth it**. The
> whole point is to keep logic **out of widgets** so it unit-tests, and to widget-test only the UI *behavior*
> that the unit test can't reach (T-020/T-024).
>
> **Honesty note:** a teaching example, not a paste-in template. It shows the shape of right-level Flutter
> tests and the evidence they produce. Run Anvil against your real screens, and route the structural move
> ("keep logic out of the widget") to **Cairn** (the Humble Object pattern, R-037), severity to **Bastion**.

---

## The scenario & the testability move

A booking screen shows a price and a **"Confirm booking"** button. The button is enabled only when a service is
selected and the quote is non-zero; tapping it calls `onConfirm` exactly once and shows a spinner. If the price
math lives *inside* the widget, the only way to test it is to pump a widget — slow and wrong level (T-024). So,
as in the Firebase example, the first move is **structural** and belongs to **Cairn**: pull the logic into a
plain Dart view-model (a *Humble Object*, R-037) so it unit-tests with no UI.

```dart
// lib/booking/booking_view_model.dart — PURE Dart: no Flutter, no Firebase, no Stripe. Unit-testable.
class Quote {
  final int subtotalPence;
  final int discountPence;
  final int totalPence;
  const Quote(this.subtotalPence, this.discountPence, this.totalPence);
}

class BookingViewModel {
  static const int maxQuantity = 20;

  /// Pure quote math — the valuable path (T-002). Clamps the discount so the total is never negative (T-010).
  static Quote quote({
    required int unitPricePence,
    required int quantity,
    int requestedDiscountPence = 0,
  }) {
    if (quantity < 1 || quantity > maxQuantity) {
      throw ArgumentError('quantity must be 1..$maxQuantity');
    }
    if (unitPricePence < 0) {
      throw ArgumentError('unitPricePence must be non-negative');
    }
    final subtotal = unitPricePence * quantity;
    final discount = requestedDiscountPence.clamp(0, subtotal);
    return Quote(subtotal, discount, subtotal - discount);
  }

  /// The button-enabled rule — also pure, so we can unit-test it without pumping a widget.
  static bool canConfirm({required bool hasService, required int totalPence}) =>
      hasService && totalPence > 0;
}
```

---

## Part 1 — Unit-test the pure Dart logic (FAST, no widgets) — T-020

No `WidgetTester`, no Firebase. We test *our* math and *our* enabled-rule (T-020/T-003): happy path, the edges
that break money logic (T-010), and the error paths (T-009). Names are sentences (T-008); Arrange-Act-Assert
shape (T-007).

```dart
// test/booking_view_model_test.dart — run with: flutter test test/booking_view_model_test.dart
import 'package:flutter_test/flutter_test.dart';
import 'package:my_app/booking/booking_view_model.dart';

void main() {
  group('BookingViewModel.quote', () {
    test('charges unitPrice × quantity with no discount', () {
      final q = BookingViewModel.quote(unitPricePence: 5000, quantity: 2);
      expect(q.totalPence, 10000); // £100.00
    });

    test('applies a valid discount', () {
      final q = BookingViewModel.quote(
          unitPricePence: 5000, quantity: 2, requestedDiscountPence: 1500);
      expect(q.totalPence, 8500);
    });

    test('never goes negative when the discount exceeds the subtotal', () {
      final q = BookingViewModel.quote(
          unitPricePence: 5000, quantity: 1, requestedDiscountPence: 9999);
      expect(q.totalPence, 0); // clamped (T-010), not −£49.99
    });

    test('treats the max quantity (20) as valid', () {
      expect(BookingViewModel.quote(unitPricePence: 100, quantity: 20).totalPence, 2000);
    });

    test('rejects a zero quantity', () {
      expect(() => BookingViewModel.quote(unitPricePence: 5000, quantity: 0),
          throwsArgumentError); // T-009
    });

    test('rejects a quantity over the maximum', () {
      expect(() => BookingViewModel.quote(unitPricePence: 5000, quantity: 21),
          throwsArgumentError);
    });
  });

  group('BookingViewModel.canConfirm', () {
    test('disabled when no service is selected', () {
      expect(BookingViewModel.canConfirm(hasService: false, totalPence: 5000), isFalse);
    });
    test('disabled when the total is zero', () {
      expect(BookingViewModel.canConfirm(hasService: true, totalPence: 0), isFalse);
    });
    test('enabled when a service is selected and the total is positive', () {
      expect(BookingViewModel.canConfirm(hasService: true, totalPence: 5000), isTrue);
    });
  });
}
```

**Evidence (real output — Forge DNA §3.3):**

```
$ flutter test test/booking_view_model_test.dart
00:01 +9: All tests passed!
```

Nine tests, ~1 s, no UI. This is where the bulk of the value sits (T-020). The button-enabled *rule* is pure, so
it's tested here — **not** by pumping a widget for each combination (that would be over-testing at the wrong
level, T-024).

---

## Part 2 — Widget-test the button's *behavior* — T-024

Now test only what the unit test can't reach: the **UI behavior** — that the widget reflects the enabled rule,
calls `onConfirm` once on tap, and shows a spinner. We pump the widget and assert observable behavior (T-001),
not internal state. The dependency (`onConfirm`) is a simple callback we control — no SDK mocking needed (T-031).

```dart
// test/confirm_booking_button_test.dart — run with: flutter test test/confirm_booking_button_test.dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:my_app/booking/confirm_booking_button.dart';

void main() {
  testWidgets('is disabled when canConfirm is false (no tap fires)', (tester) async {
    var taps = 0;
    await tester.pumpWidget(MaterialApp(
      home: ConfirmBookingButton(enabled: false, onConfirm: () => taps++),
    ));
    expect(tester.widget<ElevatedButton>(find.byType(ElevatedButton)).enabled, isFalse);
    await tester.tap(find.byType(ElevatedButton), warnIfMissed: false);
    await tester.pump();
    expect(taps, 0); // disabled → no callback (T-001 behavior, not implementation)
  });

  testWidgets('calls onConfirm exactly once when enabled and tapped', (tester) async {
    var taps = 0;
    await tester.pumpWidget(MaterialApp(
      home: ConfirmBookingButton(enabled: true, onConfirm: () => taps++),
    ));
    await tester.tap(find.text('Confirm booking'));
    await tester.pump();
    expect(taps, 1); // exactly once — no accidental double-fire
  });

  testWidgets('shows a spinner while confirming', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: ConfirmBookingButton(enabled: true, isBusy: true, onConfirm: () {}),
    ));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(find.text('Confirm booking'), findsNothing); // label hidden while busy
  });
}
```

```
$ flutter test test/confirm_booking_button_test.dart
00:02 +3: All tests passed!
```

Three widget tests over **behavior the unit test can't see** (the tap firing the callback once, the disabled
state, the spinner). Note what we did **not** do: we did not re-test the quote math through the widget — that's
proven in Part 1 (T-023). Pushing logic coverage into widget tests is the inverted-pyramid anti-pattern (T-022).

---

## When a golden test is — and isn't — worth it (T-024)

A **golden test** snapshots the *pixels* of a widget and fails if they change. It is the most expensive Flutter
test to own (brittle across fonts, platforms, and Flutter upgrades), so the Right-Level Law applies hard:

**Worth a golden test when:**
- The widget is **pixel-critical and stable** — a brand logo lockup, a precisely-spaced receipt/price card, a
  custom-painted chart where layout *is* the behavior and a regression is otherwise invisible.
- A visual regression would be a real defect that no unit/widget test would catch.

**NOT worth a golden test when:**
- The behavior is already provable by a widget test (the button calls `onConfirm`, the spinner shows) — a golden
  here adds brittleness, not proof (T-023).
- The UI changes often (every restyle re-bakes the golden → churn, the over-testing trap, Forge DNA §3.2).
- You'd be golden-testing pure logic — that's a *unit* test (T-020).

```dart
// Only for a genuinely pixel-critical, stable widget — e.g. the price-summary card:
testWidgets('price summary card matches the golden', (tester) async {
  await tester.pumpWidget(const MaterialApp(home: PriceSummaryCard(totalPence: 10000)));
  await expectLater(
    find.byType(PriceSummaryCard),
    matchesGoldenFile('goldens/price_summary_card.png'),
  );
}, skip: false); // run on a pinned font/platform in CI to keep it deterministic (T-005)
```

> If a golden flakes across platforms or font versions, that's the **determinism** problem (T-005) — pin the
> font and platform in CI, or drop the golden if its behavior is already covered. A flaky golden that blocks
> every deploy is worse than no golden (`workflows/fix-flaky-suite.md`).

---

## What went where, and why

| Behavior | Level chosen | Cite |
|----------|--------------|------|
| Quote math, discount clamp, enabled rule | **Unit** (pure Dart) | T-020 / T-023 |
| Button calls `onConfirm` once; disabled state; spinner | **Widget** (`flutter_test`) | T-024 / T-001 |
| Pixel-exact, stable price card | **Golden** (sparingly, pinned) | T-024 |
| Restyled/often-changing UI; logic via the UI | **No golden / no widget test** | T-023 / T-022 |
| Full book→pay journey on a device | **Integration** (one) | T-024 |

## The honest caveat

These tests prove the listed behaviors — the quote math, the enabled rule, and the button's tap/disabled/busy
behavior. They do **not** prove the screen is correct end-to-end or secure (`SKILL.md` → Honesty Contract). What
is **routed, not owned**, here:

- The structural move that made Part 1 possible — keeping logic out of the widget (Humble Object) → **Cairn**
  (R-037), proposed and human-approved.
- Any auth/money weakness in what `onConfirm` ultimately calls → **Bastion**; Anvil supplies the regression test
  (T-051), not the severity.
- Test-code readability → **Lens**; the CI run of `flutter test` and the store-release gate → **Relay**.
