# EMS ERP — Design System

> **Status:** **Approved** (Phase 0 signed off 2026-12-14). **Built in P1-17** (`mobile/src/theme/`, D-077); three colours were adjusted to meet their contrast targets (§3).
> **Governing rules:** Rule §17 (design system), §18 (localization), §3 (components), D-007 (raw values only in token files), D-008 (an RTL switch requires a reload), D-027 (five-tab navigation).
> **Brand colors are placeholders.** The brand primary and secondary colors below stand in until EMS brand guidelines are supplied.

---

## 1. Principles

| Principle | What it means in practice |
|---|---|
| Enterprise clarity | Use a clear hierarchy: one primary action per screen, short labels, and data shown before any decoration. |
| Appropriate density | ERP lists show enough rows to scan. Use compact rows and tables where scanning matters, and roomier cards for summaries. |
| Restrained motion | Motion explains a change of state; it never decorates. Keep durations short and honor the user's reduced-motion setting. |
| Bilingual first | Every layout is designed in both Arabic (RTL) and English (LTR) from the start. Arabic is never an afterthought. |
| Accessible by default | Meet WCAG AA contrast, use 44pt touch targets, support font scaling, and never signal status with color alone. |
| Consistency | Build every screen from the shared catalogue (Rule §3). Screens never make one-off visual decisions. |

The design takes inspiration from the usability patterns of modern enterprise software: master–detail lists, status-driven workflows, and drill-down KPIs. It does not copy any proprietary visual design.

---

## 2. Token Architecture

```text
primitives (raw palette, scales)  →  semantic tokens (light / dark)  →  component usage
mobile/src/theme/primitives.ts       mobile/src/theme/tokens/*.ts        theme.colors.surface …
```

- **Primitives** hold the raw hex values and numeric scales. They live only in `mobile/src/theme/` (D-007), and components never import them directly.
- **Semantic tokens** name a purpose, such as `surface`, `textSecondary`, or `danger`. Each theme maps every semantic token to a primitive.
- **Components** read semantic tokens only, through `useTheme()` or `createStyles()`.
- ESLint rejects raw values outside `mobile/src/theme/`: colours, spacing and size numbers, physical `left`/`right` properties, and inline style objects. *As built (D-077):* `no-restricted-syntax` rules, tested in `mobile/tests/lint/`, instead of `eslint-plugin-react-native`.

### Token Groups

| Group | Access | Example |
|---|---|---|
| Colors | `theme.colors.*` | `theme.colors.surface`, `theme.colors.textPrimary` |
| Status tones | `theme.status.*` | `theme.status.warning.fg` / `.bg` |
| Typography | `theme.typography.*` | `theme.typography.body`, `theme.typography.title` |
| Spacing | `theme.spacing.*` | `theme.spacing.md` |
| Radius | `theme.radius.*` | `theme.radius.lg` |
| Elevation | `theme.elevation.*` | `theme.elevation.level1` |
| Icon sizes | `theme.iconSize.*` | `theme.iconSize.md` |
| Motion | `theme.motion.*` | `theme.motion.duration.fast` |
| Layout | `theme.layout.*` | `theme.layout.screenGutter`, breakpoint helpers |
| Direction | `theme.direction` | `'ltr'` or `'rtl'` |

### API Sketch (TypeScript)

```ts
// mobile/src/theme/types.ts
export interface Theme {
  mode: 'light' | 'dark';
  direction: 'ltr' | 'rtl';
  colors: ColorTokens;
  status: Record<StatusTone, { fg: string; bg: string; border: string }>;
  typography: Record<TypeStyle, TextStyle>;
  spacing: Record<SpaceToken, number>;
  radius: Record<RadiusToken, number>;
  elevation: Record<ElevationLevel, ViewStyle>;
  iconSize: Record<IconSizeToken, number>;
  motion: MotionTokens;
  layout: LayoutTokens;
}

// mobile/src/theme/createStyles.ts — returns a hook, so styles update when the theme changes
export function createStyles<T extends StyleSheet.NamedStyles<T>>(
  factory: (theme: Theme) => T,
): () => T {
  return function useStyles() {
    const theme = useTheme();
    return useMemo(() => StyleSheet.create(factory(theme)), [theme]);
  };
}

// Usage inside a component file
const useStyles = createStyles(theme => ({
  container: {
    backgroundColor: theme.colors.surface,
    padding: theme.spacing.md,
    borderRadius: theme.radius.lg,
  },
}));
```

`createStyles` returns a `useStyles` hook rather than a static object. That way, switching theme, branding, or font scale re-renders the styles. This refines the example in Rule §17.

### Planned Files (each under the line limits)

`mobile/src/theme/`:

- `primitives.ts`
- `tokens/light.ts`, `tokens/dark.ts`
- `typography.ts`
- `spacing.ts`
- `elevation.ts`
- `motion.ts`
- `branding.ts`
- `ThemeProvider.tsx`
- `useTheme.ts`
- `createStyles.ts`
- `index.ts`

---

## 3. Colors

**WCAG AA targets:**

- **Body text:** 4.5:1
- **Large text and essential UI** (icons, borders of inputs, focus rings): 3:1

The ratios noted below are design estimates. **Verify every pair with a contrast checker during implementation**, and adjust the primitive if a pair fails. *As built (P1-17):* `mobile/src/theme/tests/contrast.test.ts` checks every pair. Three failed and were adjusted: light `borderStrong` to `#788799`, dark `borderStrong` to `#61789A`, and `green700` to `#147A3A` (D-077).

### 3.1 Primitive Palette

| Name | Hex | Name | Hex |
|---|---|---|---|
| `blue700` | `#174A8C` | `neutral0` | `#FFFFFF` |
| `blue600` *(brand primary placeholder)* | `#1E5AA8` | `neutral25` | `#F5F7FA` |
| `blue300` | `#6EA8F5` | `neutral50` | `#EEF2F6` |
| `blue50` | `#E6EEF9` | `neutral100` | `#D9E0E8` |
| `teal700` *(brand secondary placeholder)* | `#0F766E` | `neutral200` | `#B8C2CE` |
| `teal300` | `#2DD4BF` | `neutral400` | `#94A3B8` |
| `green700` | `#147A3A` *(was `#15803D`)* | `neutral500` | `#64748B` |
| `amber700` | `#B45309` | `neutral600` | `#475569` |
| `red700` | `#B91C1C` | `neutral800` | `#1E293B` |
| `sky700` | `#0369A1` | `neutral900` | `#0F172A` |
| `violet600` | `#7C3AED` | `ink950` | `#0B1220` |

### 3.2 Semantic Tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `background` | `#F5F7FA` | `#0B1220` | Screen background |
| `surface` | `#FFFFFF` | `#111A2B` | Cards, list containers |
| `surfaceElevated` | `#FFFFFF` + shadow | `#172338` | Sheets, modals, sticky bars |
| `surfaceMuted` | `#EEF2F6` | `#1C2A40` | Input fills, segmented backgrounds, skeletons |
| `border` | `#D9E0E8` | `#2A3A52` | Dividers, card outlines |
| `borderStrong` | `#788799` *(was `#B8C2CE`)* | `#61789A` *(was `#3B4E6B`)* | Input borders (3:1 against every surface) |
| `textPrimary` | `#0F172A` | `#E8EDF4` | Main text |
| `textSecondary` | `#475569` | `#A9B6C8` | Supporting text, captions |
| `textDisabled` | `#94A3B8` | `#5F6F86` | Disabled text. WCAG exempts it, but pair it with a disabled affordance. |
| `textInverse` | `#FFFFFF` | `#0B1220` | Text on filled primary or inverse surfaces |
| `primary` | `#1E5AA8` | `#6EA8F5` | Primary actions, links, active tab |
| `onPrimary` | `#FFFFFF` | `#0B1220` | Text and icons on `primary` |
| `primaryMuted` | `#E6EEF9` | `#16304F` | Selected rows, active chips |
| `secondary` | `#0F766E` | `#2DD4BF` | Accent highlights, the `posted` tone |
| `focusRing` | `#1E5AA8` | `#6EA8F5` | Focus indicator (3:1 minimum) |
| `overlay` | `rgba(15,23,42,0.48)` | `rgba(0,0,0,0.6)` | Scrim behind modals and sheets |

### 3.3 Semantic Status Tones

| Tone | Light fg / bg | Dark fg / bg |
|---|---|---|
| `neutral` | `#475569` / `#EEF2F6` | `#A9B6C8` / `#1C2A40` |
| `info` | `#0369A1` / `#E6F2FA` | `#38BDF8` / `#0E2C40` |
| `success` | `#147A3A` / `#E8F5EC` | `#4ADE80` / `#12301F` |
| `warning` | `#B45309` / `#FDF3E3` | `#FBBF24` / `#3A2A0E` |
| `danger` | `#B91C1C` / `#FCEBEB` | `#F87171` / `#3B1616` |
| `accent` | `#0F766E` / `#E3F4F2` | `#2DD4BF` / `#0F2E2B` |

Text in a tone always uses its `fg` color on its own `bg`, or on `surface`.

### 3.4 ERP Status Mapping

The status catalogue itself comes from the backend (Rule §4). Each status maps to a tone and an icon, so the color never stands alone. Labels come from translation keys such as `common.status.pendingApproval`.

| Status | Tone | Icon (MaterialCommunityIcons) |
|---|---|---|
| `draft` | neutral | `pencil-outline` |
| `submitted` | info | `send-outline` *(mirrored in RTL)* |
| `pending_approval` | warning | `clock-outline` |
| `approved` | success | `check-circle-outline` |
| `rejected` | danger | `close-circle-outline` |
| `returned` | warning | `undo-variant` *(mirrored in RTL)* |
| `cancelled` | neutral | `cancel` |
| `in_progress` | info | `progress-clock` |
| `on_hold` | warning | `pause-circle-outline` |
| `completed` | success | `check-all` |
| `closed` | neutral | `archive-outline` |
| `open`, `locked` | success, neutral | `lock-open-outline`, `lock-outline` |
| `overdue` | danger | `alert-circle-outline` |
| `posted` | accent | `book-check-outline` |
| `reversed` | neutral | `backup-restore` |

- **As built (P2-10):** `LifecycleBadge` shows every status in `constants/lifecycle.ts`, which also has the engine's and the documents' (`in_review`, `published`, `archived`, …). Labels are under `lifecycle.<status>`.
- **Statuses not in this table:** a module-specific status maps to one of the six tones in that module's constants.
- **Unknown statuses** fall back to `neutral` with a `help-circle-outline` icon (Rule §4: safe fallback).

### 3.5 Chart Palette (categorical, max 6 series)

| Series | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Light | `#1E5AA8` | `#0F766E` | `#B45309` | `#7C3AED` | `#BE185D` | `#4D7C0F` |
| Dark | `#6EA8F5` | `#2DD4BF` | `#FBBF24` | `#A78BFA` | `#F472B6` | `#A3E635` |

---

## 4. Typography

### Typefaces

- **IBM Plex Sans** for Latin text and **IBM Plex Sans Arabic** for Arabic.
- Both are licensed under the SIL Open Font License, so they are free for commercial use.
- They share a design family, so mixed Arabic and English screens look consistent.
- They are loaded through `expo-font` using the `@expo-google-fonts/ibm-plex-sans` and `@expo-google-fonts/ibm-plex-sans-arabic` packages (justified in D-077). Each weight is its own font family.
- Load only the weights 400, 500, 600, and 700.
- The active font family follows the UI language. Embedded Latin strings in Arabic text render with Plex Sans through fallback.

### Type Scale

Sizes are in pt. Line heights are given for Latin and for Arabic, since Arabic needs roughly 15–20% more for its ascenders, descenders, and diacritics.

| Token | Size | Line height (EN) | Line height (AR) | Weight | Use |
|---|---|---|---|---|---|
| `display` | 32 | 40 | 48 | 700 | Rare: hero KPI numbers |
| `headline` | 24 | 32 | 38 | 600 | Screen titles (large header) |
| `title` | 20 | 28 | 32 | 600 | Section titles, sheet titles |
| `subtitle` | 17 | 24 | 28 | 600 | Card titles, list group headers |
| `body` | 15 | 22 | 26 | 400 | Default text |
| `bodyStrong` | 15 | 22 | 26 | 600 | Emphasis, primary row text |
| `label` | 14 | 20 | 24 | 500 | Buttons, form labels, chips |
| `caption` | 12 | 16 | 20 | 400 | Helper text, timestamps, metadata |
| `micro` | 11 | 16 | 18 | 600 | Badges, tab labels |

### Rules

- **Case:** never apply uppercase transforms. Arabic has no letter case, and capitals hurt readability. Headings use sentence case in English.
- **Amounts:** monetary amounts and quantities use `fontVariant: ['tabular-nums']` so columns align. Confirm in Phase 1 that the font supports `tnum`.
- **Currency position:** amounts sit at the end edge of table rows.
- **Font scaling:**
  - `allowFontScaling` stays on.
  - The default `maxFontSizeMultiplier` is 1.6.
  - Dense chrome (tab labels, badges) uses 1.3.
  - Layouts must reflow, wrapping or stacking rather than truncating, at 1.6×.
- **Truncation:**
  - Truncate only identifiers in rows, with `numberOfLines` and an accessible full label.
  - Never truncate amounts or statuses.

---

## 5. Spacing, Radius, Elevation, Icons, Motion, Breakpoints

### Spacing (4-pt scale)

| Token | `none` | `xxs` | `xs` | `sm` | `md` | `lg` | `xl` | `xxl` | `xxxl` | `huge` |
|---|---|---|---|---|---|---|---|---|---|---|
| Value | 0 | 2 | 4 | 8 | 12 | 16 | 20 | 24 | 32 | 48 |

- The screen gutter is `lg` (16).
- Card padding is `lg`, or `md` in dense lists.
- The gap between related fields is `md`. The gap between sections is `xxl`.

### Radius

| Token | Value | Use |
|---|---|---|
| `none` | 0 | Full-bleed lists |
| `sm` | 4 | Badges, chips (compact) |
| `md` | 8 | Inputs, buttons |
| `lg` | 12 | Cards |
| `xl` | 16 | Bottom sheets (top corners), modals |
| `pill` | 999 | StatusBadge, filter chips, avatars |

### Border Width

| Token | Value | Use |
|---|---|---|
| `layout.borderWidth.thin` | 1 | Inputs, outlined buttons, cards |
| `layout.borderWidth.focus` | 2 | An invalid field, and the focus ring (`colors.focusRing`) of a focused field |

### Row Height and Opacity

| Token | Value | Use |
|---|---|---|
| `layout.rowHeight.default` | 56 | A one-line list row, and a setting with a switch |
| `layout.rowHeight.twoLine` | 72 | A row with a subtitle |
| `layout.rowHeight.compact` | 44 | Dense tables: ledger lines, stock moves |
| `layout.opacity.pressed` | 0.8 | A pressed button |
| `layout.opacity.disabled` | 0.5 | A disabled button or field |

### Elevation

| Level | Use | iOS shadow (color `#0F172A`) | Android `elevation` |
|---|---|---|---|
| `level0` | Flat content | none | 0 |
| `level1` | Cards | opacity 0.06, radius 3, offset (0, 1) | 1 |
| `level2` | Sticky headers and action bars | opacity 0.08, radius 8, offset (0, 2) | 3 |
| `level3` | Bottom sheets, modals | opacity 0.12, radius 16, offset (0, 6) | 8 |
| `level4` | Toasts, FAB | opacity 0.16, radius 24, offset (0, 8) | 12 |

Shadows barely show in dark mode. There, show elevation with the `surfaceElevated` color step plus a `border`.

### Icons

- **Set:** **MaterialCommunityIcons** from `@expo/vector-icons`, which ships with the Expo SDK. The app lists it, and `expo-asset`, which loads its font, as direct dependencies (D-080). It is broad and includes engineering and industrial glyphs: `chip`, `gauge`, `pipe-valve`, `server-network`, `transmission-tower`, `hard-hat`, `flash`, `water-pump`, `factory`.
- **Wrapper:** all icons render through `AppIcon`. It applies sizes and colors from tokens and mirrors directional icons automatically.
- **Allowlist:** `AppIcon` takes only the names in `APP_ICONS` (`src/components/AppIcon.tsx`). A screen that needs another glyph adds it there, so the set in use stays visible. An icon beside its text is hidden from screen readers.
- **In accessible rows:** an icon is a character of the icon font, and iOS reads every character inside an accessible row or button into its name. A pressable row or tile that contains icons therefore gets an explicit `accessibilityLabel` (`ListItem` builds one).

| Token | `xs` | `sm` | `md` | `lg` | `xl` | `xxl` | `emptyState` |
|---|---|---|---|---|---|---|---|
| Size | 14 | 16 | 20 | 24 | 32 | 48 | 64 |

**Mirrored in RTL:**

- `chevron-left` / `chevron-right`, `arrow-left` / `arrow-right`
- `undo-variant`, `redo-variant`
- `send-outline`, `reply`
- `logout`, `login`
- `format-indent-increase`, `format-list-bulleted`
- `open-in-app`, `exit-to-app`
- progress and step indicators

**Never mirrored:**

- check marks, clocks
- media play and pause
- brand logos
- numerals, currency symbols
- `help-circle`, `magnify`
- charts (see §9)

### Motion

| Token | Duration | Use |
|---|---|---|
| `instant` | 0 ms | Reduced-motion replacement |
| `fast` | 120 ms | Press feedback, toggles, chip selection |
| `normal` | 200 ms | Expand and collapse, tab content fade |
| `slow` | 300 ms | Bottom sheet and modal enter |
| `deliberate` | 400 ms | Maximum. Only for full-screen transitions. |

**Easing:**

| Curve | Cubic bezier | Use |
|---|---|---|
| Standard | `(0.2, 0, 0, 1)` | Moving within the screen |
| Decelerate | `(0, 0, 0, 1)` | Elements entering |
| Accelerate | `(0.3, 0, 1, 1)` | Elements exiting |

**Reduced motion:** when the OS setting is on (Reanimated `useReducedMotion`), replace every translate or scale animation with an opacity fade of at most `fast`, or no animation at all. Never use looping animations, except spinners on loading indicators.

### Breakpoints (window width in dp)

| Breakpoint | Width | Layout |
|---|---|---|
| `phone` | under 600 | Single column. Bottom tabs. Lists push detail screens. Dashboard grid has 1 column, or 2 for small KPI cards. |
| `tablet` | 600–899 | Master–detail for lists. Dashboard grid has 2–3 columns. Forms have a maximum width of 640. |
| `largeTablet` | 900 and above | Master–detail. Dashboard grid has 3–4 columns. A navigation rail could be considered (open question). |

Layout code reads breakpoints only through a `useBreakpoint()` hook. Width numbers never appear in screen files.

---

## 6. Themes and Branding

- **Modes:** `light`, `dark`, and `system` (the default, which follows the OS). The choice is stored as a non-sensitive preference (Rule §8).
- **Organization branding overrides** come from the backend in the bootstrap payload. They are validated on the server with Pydantic and parsed on the client with Zod.

| Field | Rule |
|---|---|
| `brand.primary` | Hex color. Must reach 4.5:1 against `onPrimary`, and against `surface` when used as link text. |
| `brand.secondary` | Hex color. Must reach 3:1 against `surface`. |
| `logo_light_url`, `logo_dark_url` | Presigned image URLs. The aspect ratio is constrained in `ScreenHeader` and the login screen. |

- **Contrast check:** the client recalculates contrast for each theme. If a brand color fails, it **automatically falls back to the default token**, logs the issue (without user data), and stays usable.
- **Dark theme:** the client derives a lighter tint of the brand primary that reaches 4.5:1 against the dark `surface`. `onPrimary` is then chosen, black or white, by contrast.
- **What branding cannot change:** status tones, semantic colors (success, warning, danger, info), typography, and spacing.

---

## 7. RTL and Localization Rules for UI

- **Layout properties:**
  - Use logical properties only: `marginStart`/`End`, `paddingStart`/`End`, `start`/`end`, and `borderStartWidth`. Text needs no `textAlign`: it follows the app's direction.
  - `left` and `right` are banned in screens and components (enforced by lint).
  - Rows use `flexDirection: 'row'`, which React Native flips automatically under RTL.
- **Direction switch:** changing between RTL and LTR follows D-008: the user confirms, then the app reloads. Text-only changes apply immediately. iOS is told the language too, so that its own pickers follow (D-097).
- **Mirroring:** mirror navigation and directional icons, progress bars (they fill from the start edge), sliders, swipe actions, and back gestures. Do not mirror the items in the "never mirrored" list (§5).
- **Number and date formatting:**
  - **Numbers:** formatted with Western digits, then mapped by the app to the chosen digit style, with the Arabic separators `٬` and `٫` for Arabic-Indic digits. Engines differ in their `Intl` numbering-system support, so the app does the mapping and iOS and Android match (D-078).
  - **Digit style:** a per-user setting (Q-010). The default is Western digits (0–9).
  - **Calendar:** force the Gregorian calendar (`-u-ca-gregory`), because some Arabic locales default to the Hijri calendar. Supporting Hijri would be an explicit future option.
  - **Dates:** shown in the user's timezone (stored in UTC). Use short formats in lists and long formats in detail views.
- **Currency:**
  - Formatted through a `CurrencyDisplay` component, from a decimal string (D-004) and an ISO code.
  - Shows the **ISO code** (EGP, SAR, OMR, USD, EUR) by default, which avoids ambiguous symbols like `$`.
  - The code sits on the side the locale's convention dictates: `EGP 1,234.50` in English. In Arabic the amount is read first, in a right-to-left isolate, so the code shows on its left (D-078).
  - **As built (P1-18):** the `money` formatter of `useFormatters()`. `CurrencyDisplay` wraps it when the first screen shows money.
- **Mixed-direction text:**
  - Applies to part, serial, and model numbers, emails, URLs, phone numbers, IBANs, document numbers, and request IDs.
  - Render these through `LtrText` (COMPONENT_LIBRARY), which sets `writingDirection: 'ltr'` and wraps the text in Unicode isolates (U+2066 … U+2069). Inside a longer translated string, use `isolateLtr` from `@/localization`.
  - Phone numbers and codes always read left to right.
  - The facts of a row in one line, such as a number, a date, and a name, go through `joinDetails` from `@/localization`, which isolates each one (D-097). Joined by hand, an Arabic date next to a Latin name is read in pieces.
- **Input:**
  - Text starts on the side the app reads from: `AppTextInput` sets it, because iOS keeps `textAlign: 'auto'` on the left in a right-to-left app (D-097).
  - Numeric, currency, email, and code inputs read left to right, and start on the same side.
- **Plurals and interpolation:** use the i18n library's plural rules. Arabic has six plural forms, so never concatenate translated fragments.

---

## 8. Accessibility

| Requirement | Rule |
|---|---|
| Touch targets | Minimum 44×44pt. Smaller visuals use `hitSlop`. |
| Labels and roles | Every interactive element has `accessibilityRole` and a translated `accessibilityLabel`. Icon-only buttons are always labelled. |
| State | Expose `accessibilityState`: disabled, selected, checked, expanded, busy. |
| Focus order | Matches the visual reading order in both directions. Sheets and modals trap focus and return it to the element that opened them. |
| Contrast | WCAG AA (§3). The focus ring is at least 3:1. |
| Font scaling | Supported up to the §4 multipliers without lost content. |
| Reduced motion | §5 rule. |
| Status | Never shown by color alone: always a tone plus a text label plus an icon. Charts use labels, markers, or patterns. |
| Announcements | Toasts and async results are announced (`AccessibilityInfo.announceForAccessibility`). Form errors are linked to their fields and announced on submit. |
| Charts | Each chart provides a text summary (`accessibilityLabel`) and can be opened as a data list. |

---

## 9. Component Patterns

Names refer to the Rule §3 catalogue. Components are built on demand (D-002).

### Screen Anatomy

```text
ScreenContainer (SafeAreaContainer + background + optional KeyboardAwareContainer)
├─ ScreenHeader      title, back (start edge), up to 2 end-edge icon actions + overflow menu
├─ ConnectionBanner  shown when offline, or with changes that haven't been sent
├─ content           SectionHeader + cards / DataList / forms
└─ sticky action bar primary action (forms, detail screens)
```

### Cards

- **AppCard:** `surface` background, radius `lg`, padding `lg`, `level1` elevation in light mode or a border in dark mode.
- **Domain cards** (ProjectCard, InvoiceCard, …) follow one layout:
  - title row: primary identifier and StatusBadge
  - 1–3 metadata lines (`caption`)
  - an optional footer with an amount or progress
- A card is tappable as a whole (it opens the detail view). It never contains more than one secondary action.

### List Rows and Density

| Density | Min height | Use |
|---|---|---|
| Default | 56pt (one line plus leading icon or avatar) | Most lists |
| Two-line | 72pt | Records with a subtitle (employee and job title) |
| Compact | 44pt | Dense tables: ledger lines, stock moves |

- **Row layout:**
  - leading avatar or icon at the start edge
  - primary text, secondary text
  - trailing value or status at the end edge
  - a chevron at the end edge, mirrored in RTL
- **Lists** are virtualized and paginated on the server (Rule §20), using `DataList`, which also pulls to refresh and loads the next page at the end (D-081).
- **Option lists** (in a `SelectField`'s sheet) mark the chosen row with a check instead of a chevron.

### Forms

- **Labels:**
  - Labels sit **above** the field, not floating, which is clearer in Arabic and at large font sizes.
  - Required fields show `*`, with the accessible label "required".
- **Helper text** goes under the field. On an error, an **error message** with an icon in the `danger` color replaces it (`FormErrorMessage`).
- **Validation timing:**
  - Validate on blur first.
  - After the first error, validate on every change.
  - On submit, scroll to and focus the first error.
- **Backend errors:** business-rule errors from the backend (codes mapped to translations) show in a form-level `ErrorState` banner.
- **Sections:** use `FormSection` with a `SectionHeader`. Long forms collapse their optional sections.
- **Multi-step forms:**
  - Use `ProgressIndicator` ("Step 2 of 4").
  - Back keeps the values already entered.
  - Steps are validated one at a time.
  - Drafts are kept where offline is approved (Rule §21).
- **Submit:**
  - A sticky action bar holds the submit button.
  - The button shows a loading state and is disabled while the request is in flight, which prevents double submission (idempotency).

### Buttons (AppButton)

| Variant | Look | Rule |
|---|---|---|
| Primary | Filled `primary` with `onPrimary` text | At most one per screen or section |
| Secondary | Outlined `borderStrong`, `primary` text | Alternative actions |
| Tertiary | Text only, `primary` | Low-emphasis actions such as "Clear filters" |
| Destructive | Filled `danger` inside a ConfirmationDialog. Outlined `danger` elsewhere. | Delete, reject, cancel request |

- **Sizes:** `sm` 36pt (with hitSlop to reach 44), `md` 44pt (the default), `lg` 52pt.
- **Labels:** buttons use verbs ("Submit request", not "OK").
- **Order:** in a row, the primary button sits at the end edge, so it flips automatically in RTL.

### StatusBadge

- Built from a tone (§3.3), a translated label, and an optional icon (§3.4).
- Uses radius `pill` and the `micro` or `label` typography.
- Never uses color alone. Its accessible label reads "Status: Pending approval".

### Feedback States

| Component | When | Content |
|---|---|---|
| `LoadingState` / `ListSkeleton` | Initial load | Skeletons mirror the final layout. Show them only after a 300 ms delay to avoid flicker. Spinners are only for short actions and app bootstrap. |
| `EmptyState` | No data | Icon (64), title, description, and an optional permission-aware action. Variants: *nothing yet*, *no results for these filters* (action: clear filters). Permission denied and offline have their own states (`AccessDeniedState`, `OfflineState`). |
| `ConnectionBanner` | The device is offline, or changes made on it haven't arrived | A warning strip at the top of every screen (`ScreenContainer`): what is shown may be out of date, or how many changes wait or weren't accepted. With changes, it opens the list of them (D-105). |
| `ErrorState` | Request failed | A translated message (mapped from the error code), a Retry button, and a small LTR-isolated "Reference: {requestId}" for support. Never fake data (Rule §19). |
| `AppToast` (`useToast`) | An operation succeeded | Non-blocking, at the top of the screen, clear of the tab bar and the keyboard, for 3.5 s. Announced to screen readers. Never used for errors that need action. Undo comes with the first action that can be undone. |

### Overlays: When to Use Which

| Component | Use for | Do not use for |
|---|---|---|
| `BottomSheet` | Pickers, filters (`FilterSheet`), action lists, short forms (up to 3 fields) | Long forms, critical confirmations |
| `AppModal` | Focused isolated tasks: signature capture, image or document preview, scanner | Standard create and edit flows (push a screen instead) |
| `ConfirmationDialog` (`useConfirm`, the platform's alert) | Destructive or irreversible actions (delete, reject, post, cancel). States the consequence and has a verb-labelled destructive button. | Success messages, information |

### Search, Filter, Sort

- **SearchBar:** debounced at 300 ms, searching on the server, with a clear button.
- **FilterBar:** a scrollable row of chips. *As built (P2-10):* one filter with "All" first, such as a status. The "Filters" button with a count badge that opens a `FilterSheet` comes with the first list that has several.
- **SortSelector:** opens in a sheet. The current sort is shown in the bar.
- Filters and sorting are reflected in the query key (TanStack Query) and run on the server.

### KPI and Stat Cards

- **Card content:**
  - a label
  - the value (tabular numerals, with the currency code when it is money)
  - the period caption
  - the change versus the comparison period, shown as an arrow, a sign, and a tone
- **Missing data:** a value that isn't available shows "—" with an explanation. It never shows a false zero.
- **Drill-down:** tapping a card drills into the underlying records, if the user has permission (requirements §8).
- **Size:** `KPICard` (compact) and `StatCard` (with a sparkline) share one token set. Each is under 150 lines.

### Charts

- Charts are wrapped in a `ChartContainer` that provides the title, period, and loading, empty, and error states, plus the accessible summary.
- Use the categorical palette (§3.5) with **a maximum of 6 series**. Group anything beyond that into "Other".
- **Axes** are always labelled with units and currency codes. Large numbers use localized abbreviations ("K/M" in English, "ألف/مليون" in Arabic).
- **Never encode meaning in color alone:** use direct labels or a legend plus markers or dash patterns.
- **RTL:** time axes run left to right in both languages, matching financial reports and exported PDFs. Titles, legends, and labels follow the layout direction. *(Proposed decision. The owner may prefer mirrored charts.)*
- The charting library is still to be decided (DECISIONS.md, open technical decisions).

---

## 10. Navigation Patterns

### Five Tabs (D-027)

| Tab | Icon | Content | Badge |
|---|---|---|---|
| Home | `home-variant-outline` | The dashboard system: widgets chosen by permissions and preferences (Rule §4) | — |
| Work | `view-grid-outline` | A **registry-driven module grid**, showing only modules that are enabled and permitted (Rule §15) | — |
| Requests | `clipboard-text-outline` | My requests plus the unified approval inbox (requirements §20) | Count of pending approvals assigned to me |
| Notifications | `bell-outline` | Notification history with deep links | Unread count |
| More | `dots-horizontal` | Profile, employee services, documents, settings (language, theme, security, sessions), Administration (permission-gated), help and about, logout | — |

- **Feature flags:** a tab whose module is off is hidden (Requests and Notifications). There are never placeholder screens. Home and More are always shown.
- **Badges:**
  - Show localized digits.
  - Cap at "99+".
  - Have an accessible label ("3 unread notifications").
  - Never show the content of confidential items.
- **Headers and back navigation:**
  - The native stack provides the headers. The back chevron sits at the start edge, so it is on the right in RTL.
  - The swipe-back gesture comes from the start edge.
  - Screen actions sit at the end edge: at most 2 icons, then an overflow menu.
- **Deep links:** notification and approval links go through the typed route registry. They open only allowlisted routes, and check permissions before showing anything.

---

## 11. Open Design Questions (for the owner)

- **EMS brand:** the official primary and secondary colors and the logo files (light and dark variants). The current colors are placeholders.
- **Digits in the Arabic interface:** Western (0–9) or Arabic-Indic (٠–٩). Should this be an organization-level default, a per-user setting, or both?
- **Brand font:** is there a mandated EMS brand font? If not, IBM Plex Sans and IBM Plex Sans Arabic are proposed.
- **Tablets:** how high a priority is tablet support? This decides when the master–detail layouts and the large-tablet navigation rail are built.
- **Charts in Arabic:** should charts mirror in RTL, or keep left-to-right time axes as proposed?
- **Currency display:** is the ISO code (EGP) acceptable everywhere, or should the local symbol (ج.م) be used in Arabic customer-facing screens?
- **Hijri calendar:** does any workflow need Hijri dates displayed alongside Gregorian (for example, Saudi or Omani operations)?
