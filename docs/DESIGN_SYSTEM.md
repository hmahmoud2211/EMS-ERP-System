# EMS ERP — Design System

> **Status:** **Approved** (Phase 0 signed off 2026-12-14) and built in P1-17 (D-077). **Redesigned on 2026-12-17** at the owner's request (D-114 to D-119): a new palette and typeface, glass surfaces, floating navigation, charts, and motion. This document describes the redesigned app.
> **Governing rules:** Rule §17 (design system), §18 (localization), §3 (components), D-007 (raw values only in token files), D-008 (an RTL switch requires a reload), D-116 (navigation).
> **Brand colors are placeholders.** The blue and indigo below stand in until EMS brand guidelines are supplied.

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
| Glass where it floats | Frosted glass marks what lies over the content: the navigation, headers, sheets, and toasts. Figures, forms, and lists stand on solid surfaces, so they stay easy to read (§11). |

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
| Glass and gradients | `theme.glass`, `theme.hero`, `theme.backdrop` | `theme.glass.fill.regular` (§11) |
| Chart series | `theme.chart` | `theme.chart[0]` (§3.5) |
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

### Files

`mobile/src/theme/`:

- `primitives.ts`, `tokens/light.ts`, `tokens/dark.ts`
- `fonts.ts`, `typography.ts`
- `spacing.ts` (spacing, radius, icon sizes, layout), `elevation.ts`, `glass.ts`, `motion.ts`
- `contrast.ts`, `branding.ts`, `createTheme.ts`
- `ThemeProvider.tsx`, `ThemePreview.tsx`, `useTheme.ts`, `useBreakpoint.ts`, `createStyles.ts`

---

## 3. Colors

**WCAG AA targets:**

- **Body text:** 4.5:1
- **Large text and essential UI** (icons, borders of inputs, focus rings): 3:1

`mobile/src/theme/tests/contrast.test.ts` checks every pair, including text on the backdrop and on the overview card's gradient, with the default brand and with two others. When a new color fails, adjust the primitive, not the test.

### 3.1 Primitive Palette

`mobile/src/theme/primitives.ts` is the list. Cool slates carry the surfaces, a vivid blue is the brand, and an indigo stands beside it.

- **Two steps for each status color.** The `…700` step carries text; the vivid `…500` step fills shapes, such as dots, bars, and icons. Emerald `#10B981` or amber `#F59E0B` as text would miss 4.5:1 on white.
- **The inks** (`ink950` to `ink50`) are the dark theme's surfaces and texts. Each surface is a little lighter than the one under it.

| Name | Hex | Name | Hex |
|---|---|---|---|
| `blue600` *(brand primary placeholder)* | `#2563EB` | `neutral0` | `#FFFFFF` |
| `blue500` | `#3B82F6` | `neutral25` | `#F4F7FB` |
| `blue400` | `#60A5FA` | `neutral50` | `#EAF0F7` |
| `indigo500` *(brand secondary placeholder)* | `#6366F1` | `neutral100` | `#DDE5EF` |
| `emerald700` / `emerald500` | `#047857` / `#10B981` | `neutral600` | `#56647A` |
| `amber700` / `amber500` | `#A84B08` / `#F59E0B` | `neutral900` | `#0F172A` |
| `red700` / `red500` | `#C81E1E` / `#EF4444` | `ink950` | `#080D17` |
| `sky700` / `sky500` | `#0369A1` / `#0EA5E9` | `ink900` | `#111827` |

### 3.2 Semantic Tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `background` | `#F4F7FB` | `#080D17` | Under every screen, with the backdrop's light over it (§11) |
| `surface` | `#FFFFFF` | `#111827` | Cards, list rows |
| `surfaceElevated` | `#FFFFFF` + shadow | `#151E2F` | Sheets |
| `surfaceMuted` | `#EAF0F7` | `#1C2739` | Input fills, skeletons |
| `track` | `#DDE5EF` | `#1C2739` | What a moving part runs in: the tabs' track, a step bar, the line of a timeline |
| `thumb` | `#FFFFFF` | `#2B3951` | The chosen part of a track |
| `border` | `#DDE5EF` | `#26334A` | Dividers, card outlines |
| `borderStrong` | `#7B899E` | `#667892` | Input borders (3:1 against every surface) |
| `textPrimary` | `#0F172A` | `#F8FAFC` | Main text |
| `textSecondary` | `#56647A` | `#94A3B8` | Supporting text, captions |
| `textDisabled` | `#94A3B8` | `#5B6B83` | Disabled text. WCAG exempts it, but pair it with a disabled affordance. |
| `textInverse` | `#FFFFFF` | `#080D17` | Text on inverse surfaces |
| `primary` | `#2563EB` | `#60A5FA` | Primary actions, links, the chosen destination |
| `onPrimary` | `#FFFFFF` | `#080D17` | Text and icons on `primary` |
| `primaryMuted` | `#EDF3FF` | `#22374D` | Chosen rows |
| `secondary` | `#6366F1` | `#818CF8` | The brand's second color, in gradients |
| `focusRing` | `#2563EB` | `#60A5FA` | Focus indicator (3:1 minimum) |
| `overlay` | `rgba(15,23,42,0.42)` | `rgba(2,6,14,0.66)` | Scrim behind sheets |

### 3.3 Semantic Status Tones

| Tone | Light fg / bg / solid | Dark fg / bg / solid |
|---|---|---|
| `neutral` | `#4B5A70` / `#EAF0F7` / `#94A3B8` | `#94A3B8` / `#1C2739` / `#667892` |
| `info` | `#0369A1` / `#E5F3FC` / `#0EA5E9` | `#38BDF8` / `#0D2A3D` / `#38BDF8` |
| `success` | `#047857` / `#E6F7F0` / `#10B981` | `#34D399` / `#0D2B24` / `#34D399` |
| `warning` | `#A84B08` / `#FEF4E2` / `#F59E0B` | `#FBBF24` / `#33260D` / `#FBBF24` |
| `danger` | `#C81E1E` / `#FDECEC` / `#EF4444` | `#F87171` / `#371A20` / `#F87171` |
| `accent` | `#4F46E5` / `#EDEEFE` / `#6366F1` | `#A5B4FC` / `#20244A` / `#818CF8` |

Text in a tone always uses its `fg` color on its own `bg`, or on `surface`. `solid` fills shapes only: dots and the parts of a bar.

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
| Light | `#2563EB` | `#0D9488` | `#A84B08` | `#7C3AED` | `#DB2777` | `#4D7C0F` |
| Dark | `#3B82F6` | `#14A394` | `#CA7A12` | `#9163F2` | `#E64C93` | `#6B9E16` |

- Series take the colors in this order, and keep them when a filter hides another series.
- Each mode has steps of its own: the light ones are too dark on an ink surface.
- The parts of a whole that are statuses, such as present and absent, take the status tones instead (§3.3), each with its name and count beside it.

---

## 4. Typography

### Typefaces

- **Inter** for Latin text and **IBM Plex Sans Arabic** for Arabic (D-114).
- Both are licensed under the SIL Open Font License, so they are free for commercial use.
- They are loaded through `expo-font` using the `@expo-google-fonts/inter` and `@expo-google-fonts/ibm-plex-sans-arabic` packages. Each weight is its own font family.
- Load only the weights 400, 500, 600, and 700.
- The active font family follows the UI language. Embedded Latin strings in Arabic text render with the Arabic font's own Latin letters.

### Type Scale

Sizes are in pt. Line heights are given for Latin and for Arabic, since Arabic needs roughly 15–20% more for its ascenders, descenders, and diacritics.

| Token | Size | Line height (EN) | Line height (AR) | Weight | Use |
|---|---|---|---|---|---|
| `metricLarge` | 36 | 44 | 52 | 700 | The one figure of a screen, in digits of one width |
| `metric` | 26 | 32 | 38 | 700 | A card's figure, in digits of one width |
| `display` | 32 | 40 | 48 | 700 | Rare |
| `headline` | 26 | 32 | 40 | 700 | The large title of a tab, and of a record |
| `title` | 20 | 28 | 32 | 600 | Section titles, sheet titles |
| `subtitle` | 17 | 24 | 28 | 600 | Card titles, a pushed screen's title |
| `body` | 15 | 22 | 26 | 400 | Default text |
| `bodyStrong` | 15 | 22 | 26 | 600 | Emphasis, primary row text, buttons |
| `label` | 14 | 20 | 24 | 500 | Form labels, chips |
| `caption` | 12 | 16 | 20 | 400 | Helper text, timestamps, metadata |
| `micro` | 11 | 16 | 18 | 600 | Badges, the navigation's names |

Titles and figures are set a little tighter in Latin. Arabic letters join, so they are never spaced.

### Rules

- **Case:** never apply uppercase transforms. Arabic has no letter case, and capitals hurt readability. Headings use sentence case in English.
- **Amounts:** monetary amounts and quantities use `fontVariant: ['tabular-nums']` so columns align.
- **Currency position:** amounts sit at the end edge of table rows.
- **Font scaling:**
  - `allowFontScaling` stays on.
  - The default `maxFontSizeMultiplier` is 1.6.
  - Dense chrome (the navigation's names, badges) uses 1.3.
  - `layout.maxFontScale.fixed` (1) is only for a large title that shares its line with another, as in Activity. It is larger than any other text already.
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
| `none` | 0 | Bars from edge to edge |
| `sm` | 8 | Icon tiles, skeletons |
| `md` | 14 | Inputs, buttons, the chosen tab |
| `lg` | 20 | Cards, list rows |
| `xl` | 24 | Action bars, toasts, and the card at the top of a screen |
| `xxl` | 32 | The navigation, sheets |
| `pill` | 999 | Badges, chips, avatars, round buttons |

### Border Width

| Token | Value | Use |
|---|---|---|
| `layout.borderWidth.thin` | 1 | Inputs, outlined buttons, cards |
| `layout.borderWidth.focus` | 2 | An invalid field, and the focus ring (`colors.focusRing`) of a focused field |

### Sizes and Opacity

| Token | Value | Use |
|---|---|---|
| `layout.rowHeight.default` | 56 | A one-line list row, and a setting with a switch |
| `layout.rowHeight.twoLine` | 72 | A row with a subtitle |
| `layout.rowHeight.compact` | 44 | Dense tables: ledger lines, stock moves |
| `layout.controlHeight` | 50 | Inputs and buttons. Every target is at least `layout.minTouchTarget` (44). |
| `layout.navBar` | 66 high, 16 from the edges, 520 wide at most | The floating navigation (§10) |
| `layout.fab` | 54 | The button that floats over a list |
| `layout.boardColumn` | 288 | A column of a `Board`, such as a stage of the pipeline: narrower than a phone, so the next column shows at the edge |
| `layout.pressedScale` | 0.97 | A pressed button or card (§12) |
| `layout.opacity.pressed` | 0.8 | Pressed, where nothing can give way, such as a link in text |
| `layout.opacity.disabled` | 0.5 | A disabled button or field |

### Elevation

| Level | Use | iOS shadow (color `#0F172A`) | Android `elevation` |
|---|---|---|---|
| `level0` | Flat content, the rows of a list | none | 0 |
| `level1` | Cards | opacity 0.05, radius 14, offset (0, 4) | 1 |
| `level2` | The card of a record's name, the navigation's button | opacity 0.08, radius 20, offset (0, 8) | 3 |
| `level3` | The overview card | opacity 0.12, radius 28, offset (0, 12) | 8 |
| `level4` | Reserved | opacity 0.16, radius 36, offset (0, 16) | 12 |

What floats on glass takes `glass.shadow` instead, which isn't drawn under the surface itself (§11). Shadows barely show in dark mode. There, show elevation with the `surfaceElevated` color step plus a `border`.

### Icons

- **Where:** the icon of a row or a card stands on an `IconTile`, a soft square in the tone of its kind. A module's color is that of its category (`config/categoryTones.ts`), so it is found by its place and not only by its name.
- **Set:** **MaterialCommunityIcons** from `@expo/vector-icons`, which ships with the Expo SDK. The app lists it, and `expo-asset`, which loads its font, as direct dependencies (D-080). It is broad and includes engineering and industrial glyphs: `chip`, `gauge`, `pipe-valve`, `server-network`, `transmission-tower`, `hard-hat`, `flash`, `water-pump`, `factory`. Lucide was suggested for the redesign and has no such glyphs (D-114).
- **Wrapper:** all icons render through `AppIcon`. It applies sizes and colors from tokens and mirrors directional icons automatically.
- **Allowlist:** `AppIcon` takes only the names in `APP_ICONS` (`src/constants/icons.ts`). A screen that needs another glyph adds it there, so the set in use stays visible. An icon beside its text is hidden from screen readers.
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
| `fast` | 150 ms | Press feedback, focus, chips |
| `normal` | 220 ms | Content that comes and goes |
| `slow` | 300 ms | Sheets |
| `deliberate` | 400 ms | Maximum |

| Spring | Use |
|---|---|
| `gentle` | What travels: a sheet, the mark behind the chosen tab |
| `snappy` | What answers a finger: a button, the plus that turns |

**Easing:**

| Curve | Cubic bezier | Use |
|---|---|---|
| Standard | `(0.2, 0, 0, 1)` | Moving within the screen |
| Decelerate | `(0, 0, 0, 1)` | Elements entering |
| Accelerate | `(0.3, 0, 1, 1)` | Elements exiting |

How they are used, and reduced motion: §12.

### Breakpoints (window width in dp)

| Breakpoint | Width | Layout |
|---|---|---|
| `phone` | under 600 | Single column. Lists push detail screens. Home's grid has 2 columns; a wide card takes both. |
| `tablet` | 600–899 | Home's grid has more columns (`BENTO_COLUMNS`). Forms have a maximum width of 640. Master–detail for lists is planned. |
| `largeTablet` | 900 and above | As `tablet`, with another step of columns. A navigation rail could be considered (open question). |

Layout code reads breakpoints only through a `useBreakpoint()` hook. Width numbers never appear in screen files.

---

## 6. Themes and Branding

- **Modes:** `light`, `dark`, and `system` (the default, which follows the OS). The choice is stored as a non-sensitive preference (Rule §8).
- **Organization branding overrides** come from the backend in the bootstrap payload. They are validated on the server with Pydantic and parsed on the client with Zod.

| Field | Rule |
|---|---|
| `brand.primary` | Hex color. Must reach 4.5:1 against `onPrimary`, and against `surface` when used as link text. |
| `brand.secondary` | Hex color. Must reach 3:1 against `surface`. |
| `logo_light_url`, `logo_dark_url` | Presigned image URLs. The aspect ratio is constrained where they show. |

- **Contrast check:** the client recalculates contrast for each theme. If a brand color fails, it **automatically falls back to the default token**, logs the issue (without user data), and stays usable.
- **Dark theme:** the client derives a lighter tint of the brand primary that reaches 4.5:1 against the dark `surface`. `onPrimary` is then chosen, black or white, by contrast.
- **Gradients:** the backdrop and the overview card take the brand's colors too. They are darkened or thinned until text reads on them, whatever the brand (`theme/glass.ts`).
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
| Reduced motion | §12. |
| Reduced transparency | Glass becomes a solid surface (§11). |
| Swipes and drags | Always a shortcut: the same action is there as a button or an accessibility action. |
| Status | Never shown by color alone: always a tone plus a text label plus an icon. Charts use labels, markers, or patterns. |
| Announcements | Toasts and async results are announced (`AccessibilityInfo.announceForAccessibility`). Form errors are linked to their fields and announced on submit. |
| Charts | Each mark that can be pressed is read out with its whole figure. Decorative charts are hidden from screen readers, because the text beside them says the same. |

---

## 9. Component Patterns

Names refer to the Rule §3 catalogue. Components are built on demand (D-002).

### Screen Anatomy

```text
ScreenContainer    backdrop, safe areas, gutter, keyboard
├─ GlassHeader     clear at the start of the content, glass once something scrolls under it
│  ├─ ScreenHeader      a pushed screen: back (start edge), the title in the middle
│  └─ TabHeader         a tab: its large title, then the search and the account
├─ ConnectionBanner when offline, or with changes that haven't been sent
├─ content          SectionHeader + cards / DataList / forms, scrolling under the glass
├─ floating         a FloatingActionButton with its words: "New employee"
└─ footer           an ActionBar (forms, detail screens)
```

- **The app draws its own header**, on both platforms (D-117). From a link, with no screen before it, "back" goes Home.
- **A record's detail screen starts with its name** on a card (`IdentityHeader`). The header shows the name only once that card has scrolled away (`named`).

### Cards

- **AppCard:** `surface` background, radius `lg`, padding `lg`, `level1` elevation in light mode or a border in dark mode.
- **HeroCard:** the brand's gradient, at most one on a screen: Home's overview, and the account on Profile.
- **BentoGrid:** cards of two sizes in rows of equal height, without holes: Home, the modules, and the quick actions.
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
- **One card per record** (`ListCard`): a hairline and no shadow, which many rows would pay for. Rows that belong together, such as settings, share one surface (`ListGroup`). In a sheet, which is a surface already, rows have lines between them (`plain`).
- **What leads a row:** a person's initials, or the icon of the list's kind of record, which the list gives once.
- **Amounts** stand in a column at the end edge, in digits of one width, with the side (debit or credit) over them.
- **Lists** are virtualized and paginated on the server (Rule §20), using `DataList`, which also pulls to refresh and loads the next page at the end (D-081).
- **Swiping** a row finds one quick and harmless action, such as "Mark as read" (`ListItem`'s `swipe`). Nothing that needs a second thought is behind a swipe.
- **Option lists** (in a `SelectField`'s sheet) mark the chosen row with a check instead of a chevron.

### Forms

- **Fields** have a filled surface and a ring that fades in with the focus. Switches, checkboxes, and radio buttons stand on the same surface (`FieldSurface`), so a form has one edge.
- **Passwords** can be shown while they are typed (`SecretTextInput`).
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
- **Leaving:** a form with entries that weren't sent asks before it is left, by the back button, a swipe, or Android's. It doesn't ask when everything is as it was, or after saving or deleting.

### Buttons (AppButton)

| Variant | Look | Rule |
|---|---|---|
| Primary | Filled `primary` with `onPrimary` text | At most one per screen or section |
| Secondary | Outlined `borderStrong`, `primary` text | Alternative actions |
| Tertiary | Text only, `primary` | Low-emphasis actions such as "Clear filters" |
| Destructive | Filled `danger` inside a ConfirmationDialog. Outlined `danger` elsewhere. | Delete, reject, cancel request |

- **Size:** one, 50pt high (`layout.controlHeight`). It grows with large text.
- **Labels:** buttons use verbs ("Submit request", not "OK").
- **Order:** in a row, the primary button sits at the end edge, so it flips automatically in RTL.

### StatusBadge

- Built from a tone (§3.3), a translated label, and an optional icon (§3.4).
- Uses radius `pill` and the `micro` or `label` typography.
- Never uses color alone. Its accessible label reads "Status: Pending approval".

### Feedback States

| Component | When | Content |
|---|---|---|
| `LoadingState` / `ListSkeleton` | Initial load | Skeletons mirror the final layout, with one band of light passing over all of them. Show them only after a 300 ms delay to avoid flicker. Spinners are only for short actions and app bootstrap. |
| `EmptyState` | No data | Icon (64), title, description, and an optional permission-aware action. Variants: *nothing yet*, *no results for these filters* (action: clear filters). Permission denied and offline have their own states (`AccessDeniedState`, `OfflineState`). |
| `ConnectionBanner` | The device is offline, or changes made on it haven't arrived | A warning strip at the top of every screen (`ScreenContainer`): what is shown may be out of date, or how many changes wait or weren't accepted. With changes, it opens the list of them (D-105). |
| `ErrorState` | Request failed | A translated message (mapped from the error code), a Retry button, and a small LTR-isolated "Reference: {requestId}" for support. A missing record (`404`) is titled "Not found", without Retry. Never fake data (Rule §19). |
| `AppToast` (`useToast`) | An operation succeeded | Non-blocking, at the top of the screen, clear of the tab bar and the keyboard, for 3.5 s. Announced to screen readers, with a short vibration. Never used for errors that need action. Undo comes with the first action that can be undone. |

### Overlays: When to Use Which

| Component | Use for | Do not use for |
|---|---|---|
| `BottomSheet` (drag it down to close) | Pickers, filters (`FilterSheet`), action lists, short forms (up to 3 fields) | Long forms, critical confirmations |
| `AppModal` | Focused isolated tasks: signature capture, image or document preview, scanner | Standard create and edit flows (push a screen instead) |
| `ConfirmationDialog` (`useConfirm`, the platform's alert) | Destructive or irreversible actions (delete, reject, post, cancel). States the consequence and has a verb-labelled destructive button. | Success messages, information |

### Search, Filter, Sort

- **SearchBar:** debounced at 300 ms, searching on the server, with a clear button.
- **FilterBar:** a scrollable row of chips. *As built (P2-10):* one filter with "All" first, such as a status. The "Filters" button with a count badge that opens a `FilterSheet` comes with the first list that has several.
- **ListSummary:** the line between the filters and the rows. At its start, how many records there are, where the API counts them; at its end, the order.
- **SortButton:** shows the current order and opens the others in a sheet. It offers only what the API allows for that list, and its first choice is the API's own order (D-118).
- Filters and sorting are reflected in the query key (TanStack Query) and run on the server.

### KPI and Stat Cards

- **Card content:**
  - a label
  - the value (tabular numerals, with the currency code when it is money)
  - the period caption
  - the change versus the comparison period, shown as an arrow, a sign, and a tone
- **Missing data:** a value that isn't available shows "—" with an explanation. It never shows a false zero.
- **Drill-down:** tapping a card drills into the underlying records, if the user has permission (requirements §8).
- **Size:** a `KPICard` is half of a phone's width. One thing may stand under its figure: a `MeterBar`, `MiniBars`, or a badge. It is read out as one.

### Charts

- **Only the API's own figures** are drawn (Rule §19). A screen without figures over time has no chart: there is no sample data, and no trend is made up from one value.

| Component | For | Rules |
|---|---|---|
| `BarChart` | One figure over time, such as the hours of each day | Thin bars with round tops on a baseline, few grid lines. Pressing a bar shows its own figure over the chart. |
| `SegmentedBar` | One whole in its parts, such as where a team stands today | At most six parts in a fixed order. Each has its name and count under the bar. |
| `ProgressRing`, `MeterBar` | A share of a limit, such as the leave that is left | Decorative: the figure stands beside it. |
| `MiniBars` | The shape of a few figures on a `KPICard` | Decorative, without axes. |
| `TrendText` | A figure against the period before | Only with data for both periods. It says the direction, not whether that is good. |

- **Series:** use the categorical palette (§3.5) with **a maximum of 6**. Group anything beyond that into "Other".
- **One axis.** Two measures of different scales are two charts.
- **Text** takes the text tokens, never a series' color.
- **A value that isn't known** is a gap, never a zero.
- **Today isn't over:** hours at work are shown until yesterday.
- **Never encode meaning in color alone:** use direct labels or a legend.
- **RTL:** time runs left to right in both languages, matching financial reports and exported PDFs. Titles, legends, and labels follow the layout direction. *(The owner may prefer mirrored charts, §13.)*
- They are drawn with views and `react-native-svg`, without a charting library (D-118). Phase 10 looks at this again for the reports.

---

## 10. Navigation Patterns

### The Floating Navigation (D-116)

A glass pill with four destinations and, in the middle, the quick actions. It stays where it is while the content scrolls under it, and it leaves while the keyboard is up. Screens pushed above the tabs cover it.

| Destination | Icon | Content | Badge |
|---|---|---|---|
| Home | `home-variant-outline` | The dashboard system: an overview card, then widgets chosen by permissions (Rule §4) | — |
| Modules | `view-grid-outline` | Every module that the user can open, by category, administration included (Rule §15) | — |
| **+** | `plus` | Quick actions: what the user may start from anywhere | — |
| Activity | `bell-outline` | Notifications, and requests with the approval inbox (requirements §20), as two titles side by side | What waits in both |
| Profile | `account-outline` | The account, the organization, settings (language, theme, security, sessions), about, and sign-out | — |

- **Feature flags:** Activity shows the list whose module is on, and is hidden when both are off. There are never placeholder screens. Home and Profile are always shown.
- **Quick actions** are an allowlist (`features/quick-actions/constants/quickActions.ts`). Each has the same permissions as the button on its own screen. Without any, there is no plus.
- **The routes** are still the five of D-027, so links and notifications open what they did before.
- **Badges:**
  - Show localized digits.
  - Cap at "99+".
  - Have an accessible label ("3 unread notifications").
  - Never show the content of confidential items.
- **Headers and back navigation:**
  - The native stack moves the screens, and the app draws the header (§9). The back chevron sits at the start edge, so it is on the right in RTL.
  - The swipe-back gesture comes from the start edge.
  - Screen actions sit at the end edge: at most 2 icons.
- **Deep links:** notification and approval links go through the typed route registry. They open only allowlisted routes, and check permissions before showing anything.

---

## 11. Glass and Light

**`GlassSurface` is the only component that draws glass.** It takes the best that the device does well (`useGlassKind`):

| Kind | Where | How |
|---|---|---|
| Liquid Glass | iOS 26 and later | `expo-glass-effect` |
| Blur | Older iOS; Android 12 and later, over a view it is told of | `expo-blur` |
| Solid | Older Android, or when the user asked for less transparency | The surface at 97% |

Over each lies a layer of the surface's own color (`glass.fill`: `subtle`, `regular`, `strong`), so text on it reads whatever moves behind it, then a highlight from the top and a thin light edge.

**Where it is used**

- The floating navigation, headers once something scrolls under them, sheets (pickers, filters, the order of a list, the quick actions), and toasts.
- **Not** under figures, forms, lists, or an action bar. They stand on solid surfaces. The button that floats over a list takes the overview card's gradient, so it is found at once.
- **Few at a time.** Each live blur costs a pass over the screen in every frame, so a screen has at most its header and the navigation, with a sheet or a toast over them. Glass over something still is drawn without a blur (`live={false}`).
- **Bars from edge to edge** (`bar`) are a plain blur with a line under them, on iOS 26 too. Liquid Glass is for shapes that float.

**The backdrop** is the light behind every screen: the brand's colors at the top, gone by the middle (`theme.backdrop`). It is one background image, not a view of its own.

**The overview card** (`theme.hero`) is a gradient from the brand's first color to its second, darkened until white text reads on it.

---

## 12. Motion and Touch

Animations run with Reanimated and gestures with Gesture Handler, off the JavaScript thread. Durations and springs: §5.

| What | How |
|---|---|
| A button, a card, or a tile under the finger | It gives a little and springs back (`PressableScale`). List rows shade instead: there are many. |
| Another tab or view | The mark slides to it (`useSlidingPill`), in the reading direction |
| A sheet | Springs up, follows the finger, and closes when it is pulled far enough (`useSheetDrag`) |
| The header | Turns to glass as the content scrolls |
| Charts | Grow from the baseline once |
| Loading | One band of light over all skeletons |

- **Reduced motion:** when the device asks for it, nothing travels. Reanimated puts each value at its end at once, sheets open in place, and skeletons stand still.
- **Nothing loops** except loading.
- **Vibration** (`haptics`) answers three things: a choice that moved (`select`), something that opened (`open`), and what is done (`success`). The device's own setting applies. Errors don't vibrate.

---

## 13. Open Design Questions (for the owner)

- **EMS brand:** the official primary and secondary colors and the logo files (light and dark variants). The current colors are placeholders. The app's icon and its splash screen are still Expo's template artwork.
- **Digits in the Arabic interface:** Western (0–9) or Arabic-Indic (٠–٩). Should this be an organization-level default, a per-user setting, or both?
- **Brand font:** is there a mandated EMS brand font? If not, Inter and IBM Plex Sans Arabic stay.
- **Tablets:** how high a priority is tablet support? This decides when the master–detail layouts and the large-tablet navigation rail are built.
- **Charts in Arabic:** should charts mirror in RTL, or keep left-to-right time axes as proposed?
- **Currency display:** is the ISO code (EGP) acceptable everywhere, or should the local symbol (ج.م) be used in Arabic customer-facing screens?
- **Hijri calendar:** does any workflow need Hijri dates displayed alongside Gregorian (for example, Saudi or Omani operations)?
