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

An icon draws a character from the icon font, and iOS reads every character inside an accessible row into the row's name. So a pressable row or tile that contains icons is given an explicit `accessibilityLabel` (as `ListItem` does).

### AppButton

**Purpose:** buttons with 44-point targets; one primary per screen or section (DESIGN_SYSTEM §9).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `label` | `string` | — | A translated verb; also the accessible name |
| `onPress` | `() => void` | — | |
| `variant` | `'primary' \| 'secondary' \| 'tertiary' \| 'destructive'` | `primary` | |
| `icon` | `AppIconName` | — | Before the label |
| `loading` | `boolean` | `false` | Shows a spinner, ignores presses, and reports `busy` |
| `disabled` | `boolean` | `false` | At `layout.opacity.disabled` |
| `accessibilityHint` | `string` | — | |

```tsx
<AppButton label={t('actions.signOut')} onPress={confirmSignOut} variant="destructive" icon="logout" />
```

### AppCard

**Purpose:** a surface that groups related content, with an optional heading. Light mode lifts it with `elevation.level1`; dark mode, where shadows barely show, gives it a border instead.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

### AppAvatar

**Purpose:** up to two initials in a circle, for people and organizations. It is decorative: the name beside it is what screen readers read. `initialsOf(name)` is exported for the same rule elsewhere.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `name` | `string` | — | The display name; Arabic names work the same way |
| `size` | `'sm' \| 'md'` | `md` | `iconSize.xl` or `iconSize.xxl` |

### StatusBadge

**Purpose:** a status as a tone, a label, and an optional icon, never as colour alone. It is read out as "Status: Active" (`states.statusLabel`).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `label` | `string` | — | Translated |
| `tone` | `StatusTone` | `neutral` | `neutral`, `info`, `success`, `warning`, `danger`, `accent` |
| `icon` | `AppIconName` | — | |

## Lists

### DataList

**Purpose:** every server-paged list (Rule §20). It is a virtualized `FlatList` that shows every state itself (Rule §19):

- a skeleton while the first page loads;
- `OfflineState` while that page waits for the network;
- `ErrorState` with Retry;
- `EmptyState`, or "No results" with Clear filters when `filtered`;
- pull to refresh;
- the next page on reaching the end. While that page loads, the footer shows a spinner. If it fails, the footer offers Retry, and reaching the end again does not ask again on its own.

| Prop | Type | Notes |
|---|---|---|
| `query` | `DataListQuery` | From `useInfiniteListQuery`, or `wholeListQuery` for a list the API returns at once |
| `renderItem` | `(item) => ReactElement` | Usually a `ListItem` |
| `keyExtractor` | `(item) => string` | The record's id |
| `header` | `ReactElement` | Stays above every state, such as a `SearchBar` |
| `empty` | `EmptyStateProps` | What an empty list says, with one permission-aware action |
| `filtered`, `onClearFilters` | `boolean`, `() => void` | Switches the empty state to "No results" |
| `twoLine` | `boolean` | The skeleton's shape, for rows with subtitles |
| `testID` | `string` | |

```tsx
const query = useInfiniteListQuery({ queryKey: usersKeys.list(filters), fetchPage: (page) => usersApi.list(filters, page) });
<DataList query={query} keyExtractor={(user) => user.id} renderItem={(user) => <ListItem title={user.display_name} onPress={() => open(user)} />} header={<SearchBar … />} filtered={search !== ''} onClearFilters={() => setSearch('')} />
```

`useInfiniteListQuery` (`@/api`) follows the API's cursor (API_CONVENTIONS §5) and joins the pages into `items`. A short list that comes whole, such as `{items}` from `/me/sessions` or `/time-zones`, goes through `wholeListQuery(query, items)` (`@/api`): one page with no next, so the same states apply. Filter it on the device only when the list is short and fixed (D-083).

### ListItem

**Purpose:** a list row: 56 points, or 72 with a subtitle (`layout.rowHeight`). With `onPress` it is a button with a chevron, mirrored right to left. With `selected` it is an option, marked with a check.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | |
| `subtitle` | `string` | A second line |
| `icon` or `leading` | `AppIconName` or `ReactNode` | `leading` for an `AppAvatar` |
| `value` | `string` | A trailing value, already formatted |
| `trailing` | `ReactNode` | Such as a `StatusBadge` |
| `onPress` | `() => void` | |
| `selected` | `boolean` | For option lists; replaces the chevron |
| `accessibilityLabel` | `string` | Defaults to the title, subtitle, and value joined with `app.listSeparator` (`, ` or `، `). Give one when `trailing` or `leading` says something |
| `accessibilityHint` | `string` | |

### SectionHeader

**Purpose:** the heading of a group of rows, cards, or fields, with one optional low-emphasis action ("See all").

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Read out as a heading |
| `action` | `{ label: string; onPress: () => void }` | A tertiary button at the end edge |

### ListSeparator

**Purpose:** the hairline between rows; `DataList` and `SelectField` use it as their `ItemSeparatorComponent`.

### ListGroup

**Purpose:** rows that belong together on one raised surface, with separators between them and an optional heading: More's menus, Security, Preferences. It draws nothing, heading included, when it has no rows, so a permission-filtered group simply disappears.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated; a header |
| `children` | `ListItem`s | Empty slots (`false`, `null`) are skipped |

```tsx
<ListGroup title={t('more.settings')}><ListItem title={t('preferences.title')} icon="tune-variant" onPress={openPreferences} /></ListGroup>
```

### SearchBar

**Purpose:** a search field with a magnifier and a clear button. The screen debounces the value with `useDebouncedValue` (300 ms, `@/hooks/useDebouncedValue`) and searches on the server.

| Prop | Type | Notes |
|---|---|---|
| `value`, `onChangeText` | `string`, `(text) => void` | |
| `placeholder` | `string` | Translated, such as "Search users"; also the field's accessible name |

## Details

### DetailRow

**Purpose:** one labelled value on a detail screen, read out as "label, value". A missing value shows "—", never a false zero.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated |
| `value` | `string \| null` | Formatted already |
| `ltr` | `boolean` | For emails, codes, and numbers |
| `children` | `ReactNode` | Instead of `value`, such as a `StatusBadge` |

## Forms

### AppTextInput

**Purpose:** a themed text field. Forms use `FormTextField`, which adds the label and the error. While focused it shows the focus ring (`colors.focusRing` at `layout.borderWidth.focus`); an invalid field keeps its danger border.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `invalid` | `boolean` | `false` | The danger border, at `layout.borderWidth.focus` |
| `ltr` | `boolean` | `false` | For emails, codes, and numbers |
| `ref` | `Ref<TextInput>` | — | React 19's ref prop; React Hook Form focuses the field with it |

Every other `TextInput` prop passes through, `onFocus` and `onBlur` included.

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

A screen hook that sends a form to the API uses `useApiForm` (`@/validation/useApiForm`, D-082). It takes the schema, the defaults, and the fields the API may name. It returns the form, `formError`, and `submitWith(send, handled?)`:

```tsx
const { form, formError, submitWith } = useApiForm({ schema: createResetPasswordFormSchema, defaultValues: { new_password: '', confirm_password: '' }, apiFields: ['new_password'] });
const submit = submitWith(async ({ new_password }) => { await reset.mutateAsync({ token, new_password }); });
```

Name the form's fields as the API names them (`new_password`), so its field errors land on them.

### SelectField and FormSelect

**Purpose:** a choice from a short list (preferences, statuses, types). The field opens a `BottomSheet` of options; the chosen one has a check. It is read out as "Label: value", or "Label, required: value" (`forms.selectLabel`). Long or searchable lists (users, projects) get dedicated selectors when their features arrive.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated; also the sheet's title |
| `value`, `onChange` | `Value \| null`, `(value) => void` | `SelectField` only; `FormSelect` takes `control` and `name` |
| `options` | `SelectOption[]` | `{ value, label, description? }`, labels translated; from the backend's configuration where admins edit them (Rule §4) |
| `placeholder` | `string` | Shown while nothing is chosen; else "Not chosen" |
| `required` | `boolean` | |
| `invalid`, `disabled` | `boolean` | `SelectField` only; `FormSelect` sets `invalid` from the form's error, which it shows as a `FormErrorMessage` |
| `variant` | `'field' \| 'row'` | `SelectField` only. `field` (default) is the bare control, labelled by its form. `row` is a settings row in a `ListGroup` that shows the label and the choice; a disabled row doesn't open |
| `icon` | `AppIconName` | The row's leading icon |

```tsx
<ListGroup><SelectField variant="row" icon="translate" label={t('preferences.language')} value={language} options={languages} onChange={changeLanguage} /></ListGroup>
```

### AppSwitch and FormSwitch

**Purpose:** an on/off setting: the label at the start edge, the switch at the end. The switch is named by the label and hinted by the description; the visible text is hidden from screen readers so it isn't heard twice.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated |
| `description` | `string` | What the setting does |
| `value`, `onValueChange` | `boolean`, `(value) => void` | `AppSwitch` only; `FormSwitch` takes `control` and `name` |
| `disabled` | `boolean` | |

### FormSection

**Purpose:** a titled group of fields in a longer form: a `SectionHeader` over its children.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated |
| `children` | `ReactNode` | |

### FormErrorMessage

**Purpose:** an error under a field or above a form's button. It is one accessibility element with the `alert` role and a polite live region, read out as the message alone.

| Prop | Type | Notes |
|---|---|---|
| `message` | `string` | Already translated |

## Layout

### ScreenContainer

**Purpose:** the frame of every screen: safe areas, the background, the gutter, the keyboard, and the `OfflineBanner` at the top.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `scroll` | `boolean` | `false` | Forms and long details scroll |
| `centered` | `boolean` | `false` | Sign-in and full-screen states |
| `inTabs` | `boolean` | `false` | A tab's screen: the tab bar keeps clear of the bottom edge |
| `footer` | `ReactNode` | — | Stays under the content and above the keyboard, such as an `ActionBar` |
| `title` | `string` | — | A pushed screen's title, shown in the native header with its back button (`useStackHeader`, D-083). The top edge is then the header's |

### ActionBar

**Purpose:** the sticky bar of one or two buttons under a form or detail screen. Pass it as `ScreenContainer`'s `footer`. The primary button goes last, so it sits at the end edge.

```tsx
<ScreenContainer scroll footer={<ActionBar><AppButton label={t('actions.cancel')} variant="secondary" onPress={cancel} /><AppButton label={t('actions.save')} onPress={submit} loading={saving} /></ActionBar>}>
```

### BottomSheet

**Purpose:** a sheet from the bottom edge for pickers, filters, and short action lists. It has a heading and a Close button. Tapping outside, the back button, the screen reader's escape gesture, or a choice also closes it.

| Prop | Type | Notes |
|---|---|---|
| `visible`, `onClose` | `boolean`, `() => void` | |
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

## Feedback

### OfflineBanner

**Purpose:** a warning strip at the top of every screen while the device is offline. `ScreenContainer` already includes it, so a screen never adds it.

The app's providers call `useNetworkStatus()` (`@/api`) once, which tells TanStack Query when the network comes and goes. `useIsOnline()` reads that state. Unknown reachability counts as online: only a known loss is offline. Reads pause offline and resume on reconnecting. Writes fail at once with the network error instead of being held, because Phase 1 has no sync queue (D-081).

### NoticeCard

**Purpose:** something the user should know or do, inside a screen: a status tone with an icon, a heading, the message, and at most one action. Home and Two-step verification use it while the role needs MFA; the recovery codes use it to say they are shown once.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `title` | `string` | — | Translated; a header |
| `message` | `string` | — | Translated |
| `tone` | `'info' \| 'warning'` | `info` | |
| `action` | `{ label, onPress }` | — | A secondary button |

### StepUpSheet and useStepUp

**Purpose:** confirming who the user is before a protected action (SECURITY §3.7). `StepUpProvider` (in `AppProviders`) renders the sheet; features never render it themselves. Wrap the API call:

```ts
mutationFn: () => stepUp.run(securityApi.disableMfa) // stepUp = useStepUp()
```

On `403 reauthentication_required`, the sheet asks for the password (or a code from the app, when MFA is on), sends `POST /auth/reauthenticate`, and runs the action once more. Closing it rejects with `StepUpCancelledError`; check `isStepUpCancelled(error)` and say nothing. The sheet's own errors, such as a wrong password, stay on it.

### ToastProvider and useToast

**Purpose:** a short success message at the top of the screen for 3.5 seconds (`TOAST_DURATION_MS`), announced to screen readers. A new message replaces the one on screen. It is never used for an error the user must act on, which stays on the screen. The app's providers mount `ToastProvider` once.

```tsx
const toast = useToast();
onSuccess: () => toast(t('users.saved'));
```

### useConfirm (the confirmation dialog)

**Purpose:** asks before a destructive or consequential action, with the platform's own alert. Resolves `true` only when the user confirms; Cancel or tapping outside resolves `false`. In `@/hooks/useConfirm`.

| Option | Type | Notes |
|---|---|---|
| `title` | `string` | A question: "Sign out?" |
| `message` | `string` | The consequence |
| `confirmLabel` | `string` | A verb for the action, never "OK" |
| `destructive` | `boolean` | Styles the action as destructive |

## Dashboard (Rule §4)

### DashboardGrid

**Purpose:** Home's grid. Widgets fill rows of equal columns, start to end: one column on a phone, two on a tablet, three on a large tablet (`DASHBOARD_COLUMNS`, DESIGN_SYSTEM §5). A last row that isn't full keeps the columns' width. Empty slots are skipped.

### DashboardWidget

**Purpose:** one widget's frame. It has a heading with an icon (a button with a chevron when `onPress` opens the screen behind it), then a skeleton while `loading`, or the error with Retry, or the content. One widget failing leaves the rest of Home working.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated |
| `icon` | `AppIconName` | |
| `onPress` | `() => void` | Opens the widget's screen from the heading |
| `loading` | `boolean` | |
| `error`, `onRetry` | `unknown`, `() => void` | The message comes from `apiErrorMessage` |

### StatCard

**Purpose:** one figure and what it counts, read out together ("Active users: 12", `dashboard.statLabel`). The value arrives formatted, in the user's digits.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated |
| `value` | `string` | Formatted with `useFormatters` |
| `icon` | `AppIconName` | |

A widget is added to Home's registry (`features/home/constants/homeWidgets.ts`) with its requirement: permissions, a module, a flag (D-083). Widgets used only by one feature stay in that feature.

## Screen States (Rule §19)

### StateMessage

**Purpose:** the shared layout of the empty, error, offline, and access states: an icon, a title (a heading), a message, one action, and a footnote.

| Prop | Type | Notes |
|---|---|---|
| `icon` | `AppIconName` | |
| `title` | `string` | |
| `message` | `string` | Optional |
| `action` | `{ label: string; onPress: () => void }` | One action, such as Retry |
| `footnote` | `string` | Translated; selectable, for support |

### LoadingState

**Purpose:** a labelled spinner for the app's start and short waits. Lists use `ListSkeleton` instead.

### ListSkeleton

**Purpose:** placeholder rows in the shape of `ListItem` while a list loads. It draws nothing for the first 300 ms, so a quick answer never flashes it, and is read out as "Loading". `DataList` uses it.

| Prop | Type | Default |
|---|---|---|
| `rows` | `number` | `6` |
| `twoLine` | `boolean` | `false` |

### EmptyState

**Purpose:** no data. `variant="empty"` says "Nothing here yet"; `variant="noResults"` says nothing matches the search or filters. Either can carry one permission-aware action.

| Prop | Type | Notes |
|---|---|---|
| `variant` | `'empty' \| 'noResults'` | Default `empty` |
| `title`, `message`, `icon` | | Override the variant's own |
| `action` | `{ label: string; onPress: () => void }` | Such as "Add user" or "Clear filters" |

### OfflineState

**Purpose:** nothing has loaded yet and the device is offline; the request resumes on reconnecting. `DataList`, `PermissionGuard`, and `ProtectedRoute` show it while their first request waits for the network.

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

## Not Built Yet

These parts of the SCREEN_INVENTORY §5 set wait for the first screen that needs them (D-002, D-081): `ScreenHeader` (pushed screens use the native header, D-083), `KPICard`, `QuickActionCard`, and `SummaryCard`, the employee and organization selectors, the date and file fields, the charts, and the approval components.

## Related: Permission Components

These live in `@/permissions`, not here, because they read the session (D-080):

- `CanAccess` shows its children only with the permissions (`permission`, `anyOf`, `allOf`), else its `fallback`.
- `PermissionGuard` puts a whole screen behind permissions, with the loading, offline, error, and access-denied states.
- `usePermissions()` gives `can`, `meets`, and `scopeOf` for logic in hooks.
