Model: qwen3.8-max
Genre: technical-docs
Topic: styling keyboard focus in a museum touchscreen web app with CSS focus-visible
Prompt: Write a technical documentation section about styling keyboard focus in a museum touchscreen web app with CSS focus-visible (120-350 words)

## Keyboard Focus Styling with `:focus-visible`

### Problem

The museum kiosk app is operated primarily by touch, where browsers synthesize focus on tap. A visible focus ring after every tap looks broken to visitors and lingers on the last-touched element. However, the same build must serve keyboard users — assistive technology, staff keyboards at the info desk, and switch devices — who require a clearly visible focus indicator.

### Approach

Use `:focus-visible` so the browser, not a heuristic we maintain, decides when focus should be drawn. It matches only when the user agent determines a visible indicator is warranted: keyboard navigation, and generally *not* touch or mouse activation.

```css
/* Suppress the ring for touch and pointer interaction */
:focus:not(:focus-visible) {
  outline: none;
}

/* Draw a high-contrast ring for keyboard interaction */
:focus-visible {
  outline: 4px solid #1a5fb4;
  outline-offset: 3px;
  border-radius: 2px;
}

/* Fallback where :focus-visible is unsupported (older kiosk WebViews) */
@supports not selector(:focus-visible) {
  :focus {
    outline: 4px solid #1a5fb4;
    outline-offset: 3px;
  }
}
```

### Guidelines

1. **Never remove outlines globally.** `* { outline: none }` makes the app unusable by keyboard and fails WCAG 2.2 SC 2.4.11 (Focus Appearance), which requires an indicator at least 2 CSS pixels thick with sufficient contrast against adjacent colors.
2. **Use `outline`, not `border` or `box-shadow` alone.** Outlines don't affect layout, so a focus ring can't shift exhibit tiles on a calibrated touchscreen.
3. **Size for the environment.** Kiosk viewing distance favors a 4 px ring at high contrast against both the light UI and dark gallery-mode theme; define the color as a custom property (`--focus-ring`) and override it per theme.
4. **Test both input paths.** Verify with Tab navigation that every interactive element shows the ring, and with touch that tapping a card never leaves a ring behind.

`@supports` fallback keeps legacy kiosk browsers functional — they will show rings on tap, which is a cosmetic, not accessibility, regression.
