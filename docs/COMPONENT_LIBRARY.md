# Component Library

The shared components in `mobile/src/components/`. Check this list before creating a component, and reuse what is here (Rule §3). Each entry gives the purpose, the props, a usage example, and the related components.

Components are built when the first real feature needs one (D-002). The planned Phase-1 set is in [SCREEN_INVENTORY.md](SCREEN_INVENTORY.md) §5.

Every shared component:

- has typed props;
- supports the light and dark themes and organization branding, through `@/theme` tokens only;
- supports Arabic and English, RTL and LTR, with translation keys for all text;
- is accessible: a role, a label where the content alone doesn't say what it is, and touch targets of at least 44 points;
- contains no business data, and has a test.

Import from `@/components`.

## Text

### AppText

**Purpose:** all text in the app, in the theme's type scale and colours, with the font-scaling limit (DESIGN_SYSTEM §4).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `variant` | `TypeStyle` | `body` | `display`, `headline`, `title`, `subtitle`, `body`, `bodyStrong`, `label`, `caption`, `micro` |
| `tone` | `'primary' \| 'secondary' \| 'inverse' \| 'onPrimary' \| 'danger' \| 'link'` | `primary` | A semantic colour, never a raw one |
| `align` | `'start' \| 'center'` | `start` | `center` only for empty and error states |

Every other React Native `Text` prop passes through. Headings take `accessibilityRole="header"`.

```tsx
<AppText variant="headline" accessibilityRole="header">{t('auth.login.title')}</AppText>
```

### LtrText

**Purpose:** shows a value that is always read left to right, such as a code, email, URL, phone number, IBAN, serial number, or document number, without its characters being reordered inside Arabic text (DESIGN_SYSTEM §7).

It sets `writingDirection: 'ltr'` and wraps the value in Unicode isolates (U+2066 … U+2069). The line still aligns to the start edge of the current direction. It builds on `AppText`, so it takes the same `variant`, `tone`, and other props.

| Prop | Type | Notes |
|---|---|---|
| `children` | `string` | The value. It is shown as given: translate or format it first. |

```tsx
<LtrText tone="secondary">{summary.email}</LtrText>
```

**Related:**

- `isolateLtr(text)` and `isolateRtl(text)` from `@/localization`, for values built into a longer translated string.
- The formatters from `useFormatters()`: money, numbers, and dates in the user's language and digit style.

## Icons and Actions

### AppIcon

**Purpose:** every icon, from MaterialCommunityIcons through the `APP_ICONS` allowlist (DESIGN_SYSTEM §5). Directional glyphs (`chevron-right`, `logout`) are mirrored right to left.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `name` | `AppIconName` | — | Add a new glyph to `APP_ICONS` first |
| `size` | `IconSizeToken` | `md` | |
| `color` | `string` | `textSecondary` | Pass a theme colour |
| `accessibilityLabel` | `string` | — | Only for an icon that stands alone; without one it is hidden from screen readers |

### AppButton

**Purpose:** buttons with 44-point targets; one primary per screen or section (DESIGN_SYSTEM §9).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `label` | `string` | — | A translated verb; also the accessible name |
| `onPress` | `() => void` | — | |
| `variant` | `'primary' \| 'secondary' \| 'tertiary' \| 'destructive'` | `primary` | |
| `icon` | `AppIconName` | — | Before the label |
| `loading` | `boolean` | `false` | Shows a spinner, ignores presses, and reports `busy` |
| `disabled` | `boolean` | `false` | |
| `accessibilityHint` | `string` | — | |

```tsx
<AppButton label={t('actions.signOut')} onPress={confirmSignOut} variant="destructive" icon="logout" />
```

### AppCard

**Purpose:** a surface that groups related content, with an optional heading.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

## Forms

### AppTextInput

**Purpose:** a themed text field. Forms use `FormTextField`, which adds the label and the error.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `invalid` | `boolean` | `false` | The danger border, at `layout.borderWidth.focus` |
| `ltr` | `boolean` | `false` | For emails, codes, and numbers |
| `ref` | `Ref<TextInput>` | — | React 19's ref prop; React Hook Form focuses the field with it |

Every other `TextInput` prop passes through.

### FormTextField

**Purpose:** a React Hook Form text field: the label, the input, and the error that replaces the helper (DESIGN_SYSTEM §9).

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | The value's type is checked against the form's |
| `label` | `string` | Translated. Required fields show `*` and are read out as "Label, required" (`forms.requiredLabel`); the visible label is hidden from screen readers so it isn't heard twice |
| `required` | `boolean` | |
| `helper` | `string` | Shown when there is no error |

Every `AppTextInput` prop passes through, except `value`, `onChangeText`, `onBlur`, and `invalid`.

```tsx
<FormTextField control={control} name="identifier" label={t('auth.login.identifier')} required ltr autoCapitalize="none" />
```

Errors come from the form's Zod schema or, through `applyApiFieldErrors` (`@/validation`), from the API's field details.

### FormErrorMessage

**Purpose:** an error under a field or above a form's button. It is one accessibility element with the `alert` role and a polite live region, read out as the message alone.

| Prop | Type | Notes |
|---|---|---|
| `message` | `string` | Already translated |

## Layout

### ScreenContainer

**Purpose:** the frame of every screen: safe areas, the background, the gutter, and the keyboard.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `scroll` | `boolean` | `false` | Forms and long details scroll |
| `centered` | `boolean` | `false` | Sign-in and full-screen states |
| `inTabs` | `boolean` | `false` | A tab's screen: the tab bar keeps clear of the bottom edge |

## Screen States (Rule §19)

### StateMessage

**Purpose:** the shared layout of the empty, error, and access states: an icon, a title (a heading), a message, one action, and a footnote.

| Prop | Type | Notes |
|---|---|---|
| `icon` | `AppIconName` | |
| `title` | `string` | |
| `message` | `string` | Optional |
| `action` | `{ label: string; onPress: () => void }` | One action, such as Retry |
| `footnote` | `string` | Translated; selectable, for support |

### LoadingState

**Purpose:** a labelled spinner for the app's start and short waits. Lists get skeletons (P1-21).

### ErrorState

**Purpose:** a failed request. It shows the API's message (`apiErrorMessage`), a Retry when `onRetry` is given, and the request id as a reference. A network failure or timeout shows the offline title and icon. It never shows stale or invented data in place of the answer.

| Prop | Type | Notes |
|---|---|---|
| `error` | `unknown` | Usually an `ApiError` |
| `onRetry` | `() => void` | Optional |

### AccessDeniedState

**Purpose:** the user lacks the permission for this screen. No action: asking for access is a request. `PermissionGuard` shows it.

### UpgradeRequiredState

**Purpose:** the API refused this app version (`426`); nothing works until the app is updated.

## Related: Permission Components

These live in `@/permissions`, not here, because they read the session (D-080):

- `CanAccess` shows its children only with the permissions (`permission`, `anyOf`, `allOf`), else its `fallback`.
- `PermissionGuard` puts a whole screen behind permissions, with the loading, error, and access-denied states.
- `usePermissions()` gives `can`, `meets`, and `scopeOf` for logic in hooks.
