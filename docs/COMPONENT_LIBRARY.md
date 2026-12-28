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
| `variant` | `TypeStyle` | `body` | `metricLarge` and `metric` for figures, `display`, `headline`, `title`, `subtitle`, `body`, `bodyStrong`, `label`, `caption`, `micro` |
| `tone` | `'primary' \| 'secondary' \| 'inverse' \| 'onPrimary' \| 'danger' \| 'link'` | `primary` | A semantic colour, never a raw one |
| `align` | `'start' \| 'center'` | `start` | `center` only for empty and error states |

Every other React Native `Text` prop passes through. Headings take `accessibilityRole="header"`.

```tsx
<AppText variant="headline" accessibilityRole="header">{t('auth.login.title')}</AppText>
```

### LtrText

**Purpose:** shows a value that is always read left to right, such as a code, email, URL, phone number, IBAN, serial number, or document number, without its characters being reordered inside Arabic text (DESIGN_SYSTEM §7).

It sets `writingDirection: 'ltr'` and wraps the value in Unicode isolates (U+2066 … U+2069). With `selectable`, for a value people copy, the isolates are left out, because they would be copied with it (D-102). The line still aligns to the start edge of the current direction. It builds on `AppText`, so it takes the same `variant`, `tone`, and other props.

| Prop | Type | Notes |
|---|---|---|
| `children` | `string` | The value. It is shown as given: translate or format it first. |

```tsx
<LtrText tone="secondary">{summary.email}</LtrText>
```

**Related:**

- `isolateLtr(text)` and `isolateRtl(text)` from `@/localization`, for values built into a longer translated string.
- `joinDetails(parts)` from `@/localization`, for a row's facts in one line, such as a number and a date: "REQ-2026-00001 · 15 Dec 2026". It leaves out the empty parts and keeps each one in its own order in Arabic (D-097). Never join such a line by hand.
- The formatters from `useFormatters()`: money, numbers, and dates in the user's language and digit style.

## Icons and Actions

### AppIcon

**Purpose:** every icon, from MaterialCommunityIcons through the `APP_ICONS` allowlist (`constants/icons.ts`, DESIGN_SYSTEM §5). Directional glyphs (`chevron-right`, `logout`) are mirrored right to left.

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
| `label` | `string` | — | A translated verb; also the accessible name, unless `accessibilityLabel` is given |
| `onPress` | `() => void` | — | |
| `variant` | `'primary' \| 'secondary' \| 'tertiary' \| 'destructive'` | `primary` | |
| `icon` | `AppIconName` | — | Before the label |
| `loading` | `boolean` | `false` | Shows a spinner, ignores presses, and reports `busy` |
| `disabled` | `boolean` | `false` | At `layout.opacity.disabled` |
| `accessibilityLabel` | `string` | `label` | What is read out instead, when the button's place on the screen says what it is for, such as "Add a file: Quotation" |
| `accessibilityHint` | `string` | — | |
| `wide` | `boolean` | `false` | Fills the width it is given, such as a form's one button |

It gives a little under the finger (`PressableScale`), and grows with a label that takes two lines.

```tsx
<AppButton label={t('actions.signOut')} onPress={confirmSignOut} variant="destructive" icon="logout" />
```

### AppCard

**Purpose:** a surface that groups related content, with an optional heading. Light mode lifts it with `elevation.level1`; dark mode, where shadows barely show, gives it a border instead.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

### PressableScale

**Purpose:** a button that gives a little under the finger and springs back (DESIGN_SYSTEM §12). Buttons, cards, and tiles are made of it; list rows shade instead. It takes every `Pressable` prop, with a plain `style`.

### IconTile

**Purpose:** an icon on a soft tinted square, at the start of a row or a card. Decorative.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `icon` | `AppIconName` | — | |
| `tone` | `'brand' \| StatusTone` | `brand` | What kind of thing it is; a module's comes from `config/categoryTones.ts` |
| `size` | `'md' \| 'lg'` | `md` | |

### FloatingActionButton

**Purpose:** the one thing to start from a list or a module's home, over its content at the end edge. It says what it does, because a plus alone means something else on every screen. Pass it as `ScreenContainer`'s `floating`, which keeps the last row clear of it. `ListScreen` draws it for its `create`.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated and shown: "New user" |
| `onPress` | `() => void` | |
| `icon` | `AppIconName` | `plus` unless given |

### AppAvatar

**Purpose:** a person's photo, or up to two initials, in a circle; for organizations too. It is decorative: the name beside it is what screen readers read. An Arabic word's initial is the letter after its article, as every such word would begin with alef. `initialsOf(name)` is exported for the same rule elsewhere.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `name` | `string` | — | The display name; Arabic names work the same way |
| `size` | `'sm' \| 'md' \| 'lg'` | `md` | `iconSize.xl`, `iconSize.xxl`, or `iconSize.emptyState` |
| `photoId` | `string \| null` | — | A stored file. The initials stay until the photo is there, or if it can't be. Not for lists: each photo asks the API for a URL of its own, which is recorded (D-102) |

`useFileUrl(fileId)` (`@/hooks/useFileUrl`) gives the short-lived URL it is drawn from, held in memory only while something shows it.

### StatusBadge

**Purpose:** a status as a tone, a label, and an optional icon, never as colour alone. It is read out as "Status: Active" (`states.statusLabel`).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `label` | `string` | — | Translated |
| `tone` | `StatusTone` | `neutral` | `neutral`, `info`, `success`, `warning`, `danger`, `accent` |
| `icon` | `AppIconName` | — | |

### LifecycleBadge

**Purpose:** where a record stands, from the status as the API sends it (`in_review`, `approved`, `locked`, …): its name, tone, and icon come from `constants/lifecycle.ts` (DESIGN_SYSTEM §3.4). A status this app doesn't know yet is shown as it came, in the neutral tone. `useLifecycleLabel()` (`@/hooks`) gives the same name for a row's accessible label or a filter. Added in P2-10, like everything on this page marked so.

| Prop | Type | Notes |
|---|---|---|
| `status` | `string` | The API's value |

### IconButton

**Purpose:** a button that is only an icon, where the icon is a familiar one, such as an arrow or a magnifier (P2-10). Its 44-point target is named by `label`, as nothing else says what it does.

| Prop | Type | Notes |
|---|---|---|
| `icon` | `AppIconName` | |
| `label` | `string` | Translated |
| `onPress` | `() => void` | |
| `disabled` | `boolean` | Such as an arrow at the last month there is (P3-07) |
| `variant` | `'plain' \| 'surface'` | `surface` is a soft round button, for a header or a sheet |
| `dot` | `boolean` | Something waits there; `label` should say so too |

### PeriodSwitcher

**Purpose:** a month, a week, or a day, with the arrows to the one before and after (P3-07). Its title is a heading that screen readers hear when it changes.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | The period, formatted already: `format.month(…)` |
| `previousLabel`, `nextLabel` | `string` | Translated: "Previous month" |
| `onPrevious` | `() => void` | |
| `onNext` | `() => void` | Leave it out at the last period there is: the arrow is disabled |
| `plain` | `boolean` | Without a surface of its own, on a card |

`@/utils/month` has what goes with it: `monthOf`, `addMonths`, `monthWindow`, and `weeksOf`.

### MonthGrid and MonthList

**Purpose:** a month as a table of days, with a chosen day (P3-09). `MonthList` adds what is on that day under it, with the states of `DataList`. The calendar, the leave calendar, and the pipeline by closing date are made of it.

| Prop | Type | Notes |
|---|---|---|
| `grid` | `MonthWeeks` | From `useMonthWeeks(day, onDay)` (`@/hooks`): the month, its weeks, and `turn` and `choose`. `from` and `to` are the days to ask the API for. |
| `day` | `string` | The chosen day |
| `lookOf` | `(date) => MonthDayLook` | Whether a day is a day off, whether something is on it, and what screen readers hear about it. `useDayLooks` (`@/features/calendar`) knows the holidays. |
| `note` | `string \| null` | `MonthList`: what is said of the chosen day, such as its holiday |
| `query`, `keyExtractor`, `renderItem`, `empty` | | `MonthList`: as in `DataList`. `wholeListQuery` makes the query. |

### Board

**Purpose:** records in columns by their status (P4-04), such as the opportunities in each stage of the pipeline. The columns stand side by side in the reading direction: a swipe goes to the next one, and the page scrolls through the longest. It belongs in a `ScreenContainer` with `scroll`.

| Prop | Type | Notes |
|---|---|---|
| `columns` | `readonly BoardColumn[]` | In the order that records go through them |

A `BoardColumn` has a `key`, its `title`, the `count` of all that is in it, a `detail` line such as what they are worth, a `tone` for its dot, and a `body`: its cards, or what it says without any. All texts are formatted already.

A column shows a few cards and the way to the rest, so the board needs no virtualization. A card is moved by a button beside what opens it, never only by dragging, so that a screen reader and one hand can do it too.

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
| `header` | `ReactElement` | Stays above every state, under the search, such as a `FilterBar` |
| `search`, `searchLabel` | `ListSearch`, `string` | From `useListSearch`: the search box, debounced |
| `sort` | `ListSort` | From `useListSort`: the order, beside the count (D-118) |
| `empty` | `EmptyStateProps` | What an empty list says, with one permission-aware action. Its `icon` is that of the list's records, which rows without their own show too |
| `filtered`, `onClearFilters` | `boolean`, `() => void` | Switches the empty state to "No results" |
| `twoLine` | `boolean` | The skeleton's shape, for rows with subtitles |
| `plain` | `boolean` | Rows with lines between them instead of cards, for a sheet |
| `testID` | `string` | |

```tsx
const query = useInfiniteListQuery({ queryKey: usersKeys.list(filters), fetchPage: (page) => usersApi.list(filters, page) });
<DataList query={query} keyExtractor={(user) => user.id} renderItem={(user) => <ListItem title={user.display_name} onPress={() => open(user)} />} header={<SearchBar … />} filtered={search !== ''} onClearFilters={() => setSearch('')} />
```

`useInfiniteListQuery` (`@/api`) follows the API's cursor (API_CONVENTIONS §5) and joins the pages into `items`. Each record stands on a card (`ListCard`). A list whose API counts its records (`resourceQueries(…, { counted: true })`) says how many there are (`ListSummary`), and the next page comes under them (`ListFooter`).

**Sorting.** `useListSort([first, …])` (`@/hooks/useListSort`) takes the orders that the API allows for this list. The first is the API's own order and sends nothing. Put `filters` into the list's query, so the API sorts and the next pages follow on. Offer only what the endpoint's allowlist has.

```tsx
const { sort, filters } = useListSort([{ key: 'name', label: 'sort.name' }, { key: 'newest', label: 'sort.newest', sort: '-created_at' }]);
const query = users.useList({ ...filters, q: search });
<DataList query={query} sort={sort} … />
```

A short list that comes whole, such as `{items}` from `/me/sessions` or `/time-zones`, goes through `wholeListQuery(query, items)` (`@/api`): one page with no next, so the same states apply. Filter it on the device only when the list is short and fixed (D-083).

### ListItem

**Purpose:** a list row: 56 points, or 72 with a subtitle (`layout.rowHeight`). What holds it draws the surface. With `onPress` it is a button with a chevron, mirrored right to left, unless `trailing` stands there. With `selected` it is an option, marked with a check.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | |
| `subtitle` | `string` | A second line |
| `icon` | `AppIconName \| null` | Unless given, the icon of the list's records; `null` for none |
| `person` | `boolean` | The title is a person's name: their initials lead |
| `leading` | `ReactNode` | Anything else at the start, such as an `AppAvatar` with a photo |
| `tone` | `'danger'` | For an action that takes something away |
| `swipe` | `SwipeAction` | One quick and harmless action behind the row, which screen readers offer too (`SwipeRow`) |
| `value` | `string` | A trailing value, already formatted. It takes at most 60% of the row and two lines, so it never pushes the title out |
| `meta` | `string` | A short third line, such as when it happened (P2-10) |
| `trailing` | `ReactNode` | Such as a `StatusBadge` |
| `onPress` | `() => void` | |
| `selected` | `boolean` | For option lists; replaces the chevron |
| `accessibilityLabel` | `string` | Defaults to the title, subtitle, and value joined with `app.listSeparator` (`, ` or `، `). Give one when `trailing` or `leading` says something |
| `accessibilityHint` | `string` | |

### ListCard

**Purpose:** the card of one record in a list: a hairline and no shadow, which many rows would pay for. `DataList` draws it. `ListGap` is the space between two.

### ListSummary and SortButton

**Purpose:** the line between a list's filters and its rows. `ListSummary` says how many records there are, where the API counts them, and how many a search found. `SortButton` shows the order and opens the others in a sheet. `DataList` draws both.

### SwipeRow

**Purpose:** a row that is pulled towards its start to find one action behind it. `ListItem`'s `swipe` draws it. Nothing that needs a second thought belongs there.

| Prop | Type | Notes |
|---|---|---|
| `action` | `SwipeAction` | `{ label, icon, tone?, onPress }`; the label short and translated |

### SectionHeader

**Purpose:** the heading of a group of rows, cards, or fields, with one optional low-emphasis action ("See all").

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Read out as a heading |
| `action` | `{ label: string; accessibilityLabel?: string; onPress: () => void }` | A tertiary button at the end edge. Give `accessibilityLabel` when several groups have the same one: "Add" is read out as "Add a skill" |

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

### RelatedGroup

**Purpose:** what belongs to a record, on the record's page: its first ones under a heading, "Show more" for the next page, and "Add" for whoever may (P4-04, shared since P4-03). Without any it says so on a card, and while it loads, fails, or waits for the network, it shows the state components (Rule §19). A customer's contacts and business, the activities of a customer or an opportunity, and a record's documents use it.

| Prop | Type | Notes |
|---|---|---|
| `title`, `empty` | `string` | Translated: the heading, and what it says without any |
| `query` | `DataListQuery<Item>` | A paged list query, such as `useList` of a feature's `resourceQueries` |
| `add` | `{ label, onPress } \| null \| false` | The button says "Add"; `label` is what a screen reader hears, such as "Add a document" |
| `renderItem` | `(item, last) => ReactElement` | A row; `last` for a timeline's end |
| `timeline` | `boolean` | The items stand on one card instead of as rows with separators |

```tsx
<RelatedGroup title={t('documents.records.title')} query={query} empty={t('documents.records.none')} add={add} renderItem={(link) => <DocumentRow document={link.document} onPress={() => open(link)} swipe={removal(link)} />} />
```

### SearchBar

**Purpose:** a search field with a magnifier and a clear button. The screen debounces the value with `useDebouncedValue` (300 ms, `@/hooks/useDebouncedValue`) and searches on the server. It has no padding at its sides: the screen's gutter, or the sheet around it, gives that.

| Prop | Type | Notes |
|---|---|---|
| `value`, `onChangeText` | `string`, `(text) => void` | |
| `placeholder` | `string` | Translated, such as "Search users"; also the field's accessible name |
| `autoFocus` | `boolean` | For a screen that is only a search (P2-10) |

### AppTabs

**Purpose:** two to four views of one screen, side by side, such as "Unread" and "All" (P2-10). Each is read out as a tab, with its badge.

| Prop | Type | Notes |
|---|---|---|
| `tabs` | `readonly AppTab[]` | `{ value, label, badge? }`; short, as they share one row |
| `value`, `onChange` | `Value`, `(value) => void` | |

### FilterBar

**Purpose:** a scrollable row of chips that narrows a list to one option, "All" first (P2-10). The choice belongs in the list's query, so the API filters. `useStatusFilter(statuses, initial?)` (`@/hooks`) gives the chips for a list's statuses, the filter for its query, and `clear`. The row is as high as its chips (`FilterChip`), and it opens at its first one in both directions.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | What the chips narrow, such as "Status"; read out with each chip |
| `options` | `readonly SelectOption[]` | |
| `value`, `onChange` | `Value \| null`, `(value \| null) => void` | `null` is all of them |

### RecordRow and RecordTreeRow

**Purpose:** a set-up record in a list or an outline: its name, its code and details, and an "Inactive" badge (P2-10). `useRecordList` gives a searched, paged list of them, and `useRecordTree` a whole list as an outline that collapses and is searched on the device; both open a record for whoever may, and offer "New …" for whoever may add one. Shown in a `ListScreen`.

| Prop | Type | Notes |
|---|---|---|
| `title`, `subtitle` | `string` | The name; the code and details, joined with " · " |
| `inactive` | `boolean` | |
| `open` | `() => void` | Absent for whoever may only look |
| `depth`, `toggle`, `expanded` | `number`, `() => void`, `boolean` | `RecordTreeRow` only: the indent, and showing or hiding what is under it |

```tsx
const list = useRecordList({ view: 'finance.view', useList: journals.useList, describe: (journal) => ({ title: name(journal.name_en, journal.name_ar), subtitle: journal.code, inactive: journal.status !== 'active' }), open: { permission: 'finance.accounts.manage', route: ROUTES.journal, param: 'journalId' }, create: { … } });
<ListScreen title={t('finance.journals.title')} {...list} renderItem={(journal) => <RecordRow {...list.row(journal)} />} keyExtractor={(journal) => journal.id} />
```

### FileRow and UploadRow

**Purpose:** a file (P2-10). `FileRow` is a stored one: its name and size, and why it can't be opened, while it is being checked or once the virus check refused it. Pressing it opens it in the system's viewer (`useOpenFile`, D-096). `UploadRow` is one being sent, with its progress, its problem, Retry, and Remove; `FormFileUpload` draws it.

| Prop | Type | Notes |
|---|---|---|
| `file` | part of `FileRead` | `FileRow` |
| `caption`, `note` | `string` | `FileRow`: instead of the size, such as "Version 2 · Dana"; a short third line |
| `item`, `progress`, `onRetry`, `onRemove`, `disabled` | | `UploadRow` |

### VersionList

**Purpose:** the versions of something that is drafted and then published for good, such as a workflow or a form (P2-10). `useRecordVersions` gives its rows and the one way to change the record: opening its draft, or starting one.

## Details

### DetailRow

**Purpose:** one labelled value on a detail screen, read out as "label, value". A missing value shows "—", never a false zero.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated |
| `value` | `string \| null` | Formatted already |
| `ltr` | `boolean` | For emails, codes, and numbers |
| `children` | `ReactNode` | Instead of `value`, such as a `StatusBadge` |

### IdentityHeader

**Purpose:** the top of a person's or an account's details: the avatar, the name as the heading, a second line read left to right (such as an email), and badges.

| Prop | Type | Notes |
|---|---|---|
| `name` | `string` | Also the avatar's initials |
| `detail` | `string \| null` | Optional; shown left to right |
| `photoId` | `string \| null` | A person's photo, in the larger circle; null when they have none (`AppAvatar`) |
| `children` | `ReactNode` | Badges under the name, such as a `StatusBadge` |

On a screen that starts with it, pass `named` to `ScreenContainer`: the header shows the name only once this has scrolled away.

### TimelineItem and ActivityItem

**Purpose:** things in order, with a line from each mark to the next. `TimelineItem` is one step of something, such as an approval's: pass it what it says as `children`, the status in words included, because the mark is decorative. `lifecycleLook(status)` (`constants/lifecycle`) gives the icon and the tone. `ActivityItem` is one thing that happened, such as a notification on Home.

| Prop | Type | Notes |
|---|---|---|
| `icon`, `tone` | `AppIconName`, `'brand' \| StatusTone` | |
| `last` | `boolean` | No line goes on from it |
| `title`, `detail`, `when`, `fresh`, `onPress` | | `ActivityItem`: the texts, formatted; `fresh` marks what the user hasn't seen, and is read out |

### RecordStatusRow

**Purpose:** a set-up record's status on its detail screen: a `DetailRow` with "Active" or "Inactive" (P2-10).

### ReachList, ContactSheet, and ContactsGroup

**Purpose:** reaching a customer, a supplier, a lead, or somebody there (P6-12; the CRM's before).

- **`ReachList`** (`who`, `title`): the numbers and addresses; a tap calls or writes. Without any, nothing shows.
- **`ContactSheet`** (`contact`, `onClose`, `onEdit`): what to do with somebody. `null` keeps it closed.
- **`ContactsGroup`** (`query`, `onAdd`, `onEdit`): the people of a record, each opening the sheet. Without `onAdd` and `onEdit` they can only be reached.

### ActionList

**Purpose:** a record's actions as a group of rows under its details, such as Suspend or Deactivate. Each action opens its own confirmation; an empty list draws nothing, so a screen passes only the actions the user may take.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated, such as "Actions" |
| `items` | `readonly ActionItem[]` | `{ key, label, icon, destructive?, onPress }`; the label is a translated verb. What takes something away is red, and goes last |

`useStatusActions` (`@/hooks`) gives Activate, Deactivate, and Delete for a set-up record, each confirmed (P2-10). `useDeleteAction` gives Delete alone, for a record that has no status, such as a holiday or a contract (P3-03).

## Forms

### AppTextInput

**Purpose:** a themed text field. Forms use `FormTextField`, which adds the label and the error. While focused the focus ring fades in (`colors.focusRing` at `layout.borderWidth.focus`); an invalid field keeps its danger border. A value too long for the field ends in an ellipsis on iOS too, until it is edited (P3-03).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `invalid` | `boolean` | `false` | The danger border, at `layout.borderWidth.focus` |
| `ltr` | `boolean` | `false` | For emails, codes, and numbers: they read left to right, and still start under their label, on the right in Arabic |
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
| `accessibilityLabel` | `string` | Read out instead of the label, where several fields share one, such as the price of each line (P6-12) |

Every `AppTextInput` prop passes through, except `value`, `onChangeText`, `onBlur`, and `invalid`. With `secureTextEntry` it is a `SecretTextInput`: a button at its end shows what was typed, until it is pressed again.

```tsx
<FormTextField control={control} name="identifier" label={t('auth.login.identifier')} required ltr autoCapitalize="none" />
```

Errors come from the form's Zod schema or, through `applyApiFieldErrors` (`@/validation`), from the API's field details.

A screen hook that sends a form to the API uses `useApiForm` (`@/validation/useApiForm`, D-082). It takes the schema, the defaults, and the fields the API may name. It returns the form, `formError`, `unsaved`, and `submitWith(send, handled?)`:

```tsx
const { form, formError, submitWith } = useApiForm({ schema: createResetPasswordFormSchema, defaultValues: { new_password: '', confirm_password: '' }, apiFields: ['new_password'] });
const submit = submitWith(async ({ new_password }) => { await reset.mutateAsync({ token, new_password }); });
```

The checks that schemas share are in `@/validation`, each given `t`:

| From | Checks |
|---|---|
| `fields` | Texts, emails, phones, codes, names, whole numbers, and `orNull` for a body |
| `choices` | `requiredChoice` and `requiredOneOf`, for a picker that starts empty; `requireOrder`, for days that follow one another |
| `codes` | `countryField` and `currencyField`, by their shape; the API knows which exist. `websiteField`. `barcodeField` for a form, and `isBarcode` for what a scanner read (P6-04) |
| `uploads` | `uploadedFiles`: the form waits for files on their way |

Name the form's fields as the API names them (`new_password`), so its field errors land on them.

### SelectField and FormSelect

**Purpose:** a choice from a short list (preferences, statuses, types). The field opens a `BottomSheet` of options; the chosen one has a check. It is read out as "Label: value", or "Label, required: value" (`forms.selectLabel`). Lists from the API, such as users or projects, use `RecordPicker`.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Translated; also the sheet's title |
| `value`, `onChange` | `Value \| null`, `(value) => void` | `SelectField` only; `FormSelect` takes `control` and `name` |
| `options` | `SelectOption[]` | `{ value, label, description?, icon? }`, labels translated; from the backend's configuration where admins edit them (Rule §4) |
| `placeholder` | `string` | Shown while nothing is chosen; else "Not chosen" |
| `required` | `boolean` | |
| `invalid`, `disabled` | `boolean` | `SelectField` only; `FormSelect` sets `invalid` from the form's error, which it shows as a `FormErrorMessage` |
| `variant` | `'field' \| 'row' \| 'stackedRow'` | `SelectField` only. `field` (default) is the bare control, labelled by its form. `row` is a settings row in a `ListGroup` that shows the label and the choice; a disabled row doesn't open. `stackedRow` is the same with the choice under the label, for long names such as an organization's |
| `icon` | `AppIconName` | The row's leading icon |
| `searchable` | `boolean` | Puts a `SearchBar` over the options, which filters them as typed, for a longer list that is all on the device (P2-04) |
| `onChosen` | `(value) => void` | `FormSelect` only: told once the user has chosen, such as to clear what another choice led to (P2-10) |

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
| `variant` | `'field' \| 'row' \| 'plain'` | `AppSwitch` only. `field` (default) has the surface of a form's fields, `row` is in a `ListGroup` or a list's card, and `plain` in an `AppCard` |

`FormSwitch` shows its field's error under the switch, such as a required switch left off. Its `onSwitched(value)` is told once the user has switched it, such as to fill in what it opens (P2-10).

### ChoiceRow, FormCheckbox, and FormRadioGroup

**Purpose:** a box to tick, or one choice among a handful that are all in view. `ChoiceRow` is the row they share: the mark (`checkbox-*` or `radiobox-*`), then the label and an optional description, at least 44 points high, with the `checkbox` or `radio` role and its checked state. `FormCheckbox` binds one to a true-or-false field, such as an acknowledgement; `FormRadioGroup` lists its options as radios under its label and binds the chosen value. A longer list belongs in `FormSelect`.

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | `FormCheckbox`: a boolean field; `FormRadioGroup`: the chosen value, or `null` |
| `label` | `string` | Translated |
| `description` | `string` | `FormCheckbox`: a line under the label |
| `options` | `readonly SelectOption[]` | `FormRadioGroup` only |
| `required` | `boolean` | A required checkbox must be ticked |
| `helper`, `disabled` | | `helper`: `FormRadioGroup` only |

`ChoiceRow` itself takes `kind` (`'checkbox' \| 'radio'`), `selected`, `onPress`, `label`, `description`, `accessibilityLabel`, `invalid`, and `disabled`.

### FieldSurface

**Purpose:** what a switch, a checkbox, or a few radio buttons stand on in a form, so that they line up with the text fields around them. It takes `invalid`, `children`, and every `View` prop.

### MultiSelectField and FormMultiSelect

**Purpose:** several choices from a short list. The field shows the choices, or their count past a few (`forms.chosenCount`), and opens a sheet of options to tick; the values keep the options' order. `FormMultiSelect` adds the label and the error.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Also the sheet's title |
| `value`, `onChange` | `readonly Value[]`, `(value: Value[]) => void` | `MultiSelectField` only; `FormMultiSelect` takes `control` and `name` |
| `options` | `readonly SelectOption<Value>[]` | |
| `required`, `invalid`, `disabled` | `boolean` | `invalid`: `MultiSelectField` only |
| `helper` | `string` | `FormMultiSelect` only |

### FormCurrencyField

**Purpose:** an amount of money: the amount as a decimal string, never a float (Rule §13), and its ISO 4217 currency, side by side. The field holds a `MoneyInput` (`{ amount, currency }`). With one currency it is shown rather than chosen. An error on either part shows under the field; the currency's picker is read out as "Label: currency" (`forms.currency`).

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | A `MoneyInput` field |
| `label` | `string` | Translated |
| `currencies` | `readonly string[]` | The codes that may be chosen, from the organization's settings |
| `required`, `helper`, `disabled` | | |

### FormDateRangeField

**Purpose:** a range of days, such as a trip: two `DateField`s under one label, read out with "from" and "to" (`forms.rangeStart`, `forms.rangeEnd`). The end can't be picked before the start. While they are empty they show "From" and "To" (`forms.from`, `forms.to`). The field holds a `DateRangeInput` (`{ start, end }`, calendar dates or `null`).

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | A `DateRangeInput` field |
| `label` | `string` | Translated |
| `required`, `helper`, `disabled` | | |

### FormDuration

**Purpose:** a length of time, typed as hours and minutes side by side, such as overtime or an entry of a timesheet (P3-11). The form has the fields `hours` and `minutes`. In the schema, `durationFields(t)` adds them and `requireDuration(t)` checks them together: more than nothing, and at most a day. `durationMinutes` and `toDuration` (`@/validation/duration`) turn them into the API's minutes and back, and `durationField` puts the API's error about `minutes` on the hours.

| Prop | Type | Notes |
|---|---|---|
| `control` | `Control<Values>` | Of a form with `hours` and `minutes` |

```tsx
<FormDuration control={control} />
```

### FormSection

**Purpose:** a group of fields in a longer form: a `SectionHeader`, when it has a title, over its children.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated; optional |
| `children` | `ReactNode` | |

### FormLines and FormLineRow

**Purpose:** the `lines` of a form, such as a stock operation's or a purchase request's (P6-12, D-172). One line is open at a time to be written; the others are rows that say what they hold, or that they are incomplete. `useFormLines` (`@/hooks/useFormLines`) keeps which is open, and adds and removes lines.

| Prop | Type | Notes |
|---|---|---|
| `lines` | `FormLinesState<Line>` | From `useFormLines(control, { emptyLine, max, isStarted })` |
| `renderFields` | `(row: FormLine<Line>) => ReactNode` | The fields of the open line; `row.index` names them |
| `describe` | `(line: Line) => FormLineText` | `title`, `quantity`, and `details` of a closed line, formatted |
| `title` | `string` | "Lines" by default |

### ContactFields and BankDetailsFields

**Purpose:** the fields of somebody to talk to at a customer or a supplier, and of an employee's or a supplier's bank account (P6-12). Their schemas are `createContactSchema` (`@/validation/contacts`) and `createBankDetailsSchema` (`@/validation/bankDetails`). Both take `control` and `editing`: a contact kept already can be marked as left, and a bank account's number never changes.

### FormErrorMessage

**Purpose:** an error under a field or above a form's button. It is one accessibility element with the `alert` role and a polite live region, read out as the message alone.

| Prop | Type | Notes |
|---|---|---|
| `message` | `string` | Already translated |

### FormFieldFrame

**Purpose:** a form control's frame: the label above it, and the error, or else the helper, below. `FormTextField`, `FormSelect`, `FormRecordPicker`, `FormDateField`, and the P2-04 controls use it; build a new form control on it rather than repeating the layout.

| Prop | Type | Notes |
|---|---|---|
| `ref` | `Ref<FormFieldHandle>` | **Pass `field.ref`.** The first field found wrong then comes into view, whatever its control (`FormFieldAnchor`, P3-03) |
| `input` | `RefObject` | The text input inside, if there is one: it takes the keyboard too |
| `label` | `string` | Translated. The control reads it out, so screen readers skip it here |
| `required` | `boolean` | Marks the label |
| `error`, `helper` | `string` | Translated; the error replaces the helper |
| `children` | `ReactNode` | The control |

### FormFieldAnchor

**Purpose:** what brings a form field into view when Save finds it wrong (P3-03, DESIGN_SYSTEM §9). Only a text input can take the focus, so without this a missing choice or date further down left Save silent. `FormFieldFrame` is built on it, and so are `FormCheckbox` and `FormSwitch`, which have no frame. It takes `ref` (`field.ref`), `input`, and `children`.

It asks the screen to scroll with `useBringIntoView` (`@/hooks/useBringIntoView`), which a scrolling `ScreenContainer` answers. A field that is in view already stays where it is.

### FormProblem

**Purpose:** why a form wasn't saved, after its fields: the API's error that names no field. It comes into view when it appears, because Save can be pressed from anywhere in the form (P3-03). `FormScreen` and `StepsScreen` use it for their `formError`; a screen doesn't need it itself.

### ChoiceButton

**Purpose:** the closed field of a picker: the choice, or a placeholder in the secondary tone, and a chevron. `SelectField`, `RecordPicker`, and `DateField` use it, so every picker looks and reads out the same: "Label: value", or "Label, required: value".

| Prop | Type | Notes |
|---|---|---|
| `shown`, `chosen` | `string`, `boolean` | What the field shows, and whether it is a choice or a placeholder |
| `accessibilityLabel` | `string` | Translated, such as "Department, required: Sales" |
| `onPress`, `expanded` | `() => void`, `boolean` | Opens its sheet; whether the sheet is open |
| `invalid`, `disabled` | `boolean` | |

### RecordPicker and FormRecordPicker

**Purpose:** picks one record from an API list too long for `SelectField`, such as a department, a manager, or an account. A sheet with search and paging opens on press, and loads only while it is open. `FormRecordPicker` binds it to React Hook Form and shows its label and error.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Also the sheet's title |
| `value` | `string \| null` | The chosen record's id (`FormRecordPicker`: `control` and `name` instead) |
| `valueLabel` | `string \| null` | The chosen record's name when the form opens |
| `source` | `RecordSource<Item>` | From the feature's queries: how to list, search, and name the records (`@/api`) |
| `onChange` | `(option: RecordOption \| null) => void` | |
| `clearable` | `boolean` | Offers "None", for an optional choice |
| `onChosen` | `(option: RecordOption \| null) => void` | `FormRecordPicker` only: told once the user has chosen, such as to keep the record's name beside its id (P2-10) |
| `placeholder`, `invalid`, `disabled`, `required` | | |

```tsx
<FormRecordPicker control={control} name="department_id" label={t('employees.form.department')} source={sources.departments} clearable />
```

### DateField and FormDateField

**Purpose:** a field for one day, such as a joining date, or a time of day: the system's own picker, a dialog on Android and a sheet on iOS, in the interface language (`@react-native-community/datetimepicker`, D-084). Dates are calendar dates, `YYYY-MM-DD`, shown with `useFormatters().calendarDate` so they never shift by a day. Times are clock times, `HH:MM`, shown with `useFormatters().clockTime` and never moved between time zones. On iOS the month runs the way the app's language does, because `useNativeLanguage` passes the language on (D-097).

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Also the sheet's title |
| `value`, `onChange` | `string \| null`, `(value: string) => void` | `FormDateField`: `control` and `name` instead |
| `mode` | `'date' \| 'time'` | Default `date` (P2-04) |
| `minimumDate`, `maximumDate` | `string` | Calendar dates |
| `placeholder` | `string` | Shown while it is empty; by default "Not chosen" (`forms.nothingChosen`), which is also what is read out |
| `onClear` | `() => void` | `DateField`: offers to take the value out again. `FormDateField` takes `clearable` instead (P2-10) |
| `onChosen` | `(value: string) => void` | `FormDateField`: after a day was chosen, such as to fill in the last day from the first (P3-09) |
| `invalid`, `disabled`, `required` | `boolean` | |

**Done takes what the picker shows.** While nothing is chosen, the iOS sheet (`DatePickerSheet`) starts from today or now, or the nearest day allowed, and marks it as if it were chosen. Done then chooses it; Close leaves the field empty (P3-03). Android's dialog does the same with OK and Cancel.

### RecordsPicker and FormRecordsPicker

**Purpose:** picks several records from an API list, such as a meeting's people (P2-10). A sheet with search and paging; what was chosen already is at its top, to take out again.

| Prop | Type | Notes |
|---|---|---|
| `label` | `string` | Also the sheet's title |
| `value`, `onChange` | `readonly RecordOption[]`, `(value) => void` | With their names; `FormRecordsPicker`: `control` and `name` instead |
| `source` | `RecordSource<Item>` | As for `RecordPicker` |
| `placeholder`, `invalid`, `disabled`, `required`, `helper` | | `helper`: `FormRecordsPicker` only |

### FormFileUpload and AddFileSheet

**Purpose:** a form's files (P2-10, D-092, D-096). "Add a file" opens a sheet with the device's files, its photos, and the camera. Each file is uploaded as soon as it is chosen, on its own, with its progress (`useUploads`); the form then sends only their ids. The field holds `UploadItem`s: `uploadedIds(items)` gives what the API takes, and `uploadProblem(items)` says whether one is still on its way or failed, for the schema. Leaving the form stops what is being sent. An empty file is refused at once, with a reason, and never sent.

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | A field of `UploadItem[]` |
| `label`, `helper`, `required`, `disabled` | | |
| `purpose` | `string` | What the files are for, such as `documents.version`: it decides the types allowed |
| `maxFiles` | `number` | Default 1 |
| `filesOnly` | `boolean` | Default `false`. For what is never a photo, such as a spreadsheet: straight to the device's files (P3-13) |

`usePickFiles(limit)` (`@/hooks/usePickFiles`) picks from one place and says with a toast when that didn't work. Both ways use it.

### FileImportScreen

**Purpose:** many records at once from a CSV file (P6-14, D-174): what importing does, how to write the file, the file, and what its check found. The employees, customers, products, and suppliers use it.

It takes what `useImportScreen(options)` (`@/hooks/useImportScreen`) returns. A module gives the hook its API (`fileImportApi(path)` of `@/api`), upload purpose, grant, columns, and words. The hook shares the headings, asks before importing, and opens the list afterwards.

### ImportColumnsCard and ImportCheckCard

**Purpose:** a file to import (D-112, D-132). `ImportColumnsCard` says how to prepare it, shares the headings, and explains each column on demand, the needed ones marked. `ImportCheckCard` shows the check of the file: loading, its error with Retry, "No problems found" with what it holds, or the problems with their row and column, the first hundred, and "Check again".

| Prop | Type | Notes |
|---|---|---|
| `message`, `groups`, `required`, `describe`, `onShare` | `ImportColumnsCard` | `groups` of `{ title?, columns }`; `describe(column)` is its explanation |
| `check`, `ready`, `advice` | `ImportCheckCard` | The check's query; `ready(check)` says what the file holds; `advice`, how to put problems right |

`useFileImport(options)` (`@/hooks/useFileImport`) holds the file's field, checks it once it is uploaded (only again when asked), and imports it once confirmed, checking again when the API says something changed (`hasProblems`). `useImportScreen` uses it.

### CodeAndNames

**Purpose:** a set-up record's code, then its name in English and in Arabic, one of them at least (P2-10).

| Prop | Type | Default | Notes |
|---|---|---|---|
| `control` | from `useForm` | — | |
| `code` | `Path \| null` | `code` | `null` for a record without one |
| `codeLocked` | `boolean` | `false` | The code can't change once the record exists |
| `systemCode` | `boolean` | `false` | A lower-case code, such as a workflow's |
| `english`, `arabic` | `Path` | `name_en`, `name_ar` | |
| `labels` | `{ english, arabic }` | "Name in …" | Translated |

### FormCondition

**Purpose:** when something applies: always, or when all or any of a few comparisons are true (P2-10, D-089). It is data, never code (Rule §4). Each row takes a fact, a comparison that fits it, and a value. A stored condition that its rows can't show is kept as it is until another is chosen. It draws nothing when there is nothing to compare.

| Prop | Type | Notes |
|---|---|---|
| `control`, `name` | from `useForm` | A `ConditionValues` field, checked by `conditionField(t, facts)` |
| `label`, `noneLabel` | `string` | What it decides ("Applies"), and what having none means ("Always") |
| `facts` | `readonly ConditionFact[]` | `{ name, label, kind, options?, currencies? }` |

`toConditionValues(condition, facts)` and `toCondition(values, facts)` turn the API's condition into the field's values and back; `useConditionText()` says one in words for a detail screen.

### DynamicForm

**Purpose:** a form the backend defines (Rule §4, D-090): a published form version's sections, each with the fields that show for the values so far. Every field type maps to a control on this page; there is no other kind. A field shows and is required as its `visible_when` and `required_when` conditions say, decided as on the server, so a condition that can't be decided neither shows nor requires it. A hidden field keeps its value while the user edits, but it is never sent.

| Prop | Type | Notes |
|---|---|---|
| `definition` | `DynamicFormDefinition` | From `parseFormDefinition(version.form_schema)`, which returns `null` for a definition it can't use; field types it doesn't know are left out |
| `control` | `Control<DynamicFormValues>` | The values are under `values`, keyed by field |
| `sources` | `DynamicFormSources` | `employee` and `department` `RecordSource`s, from the features' queries, and `filePurpose`, what the form's files are uploaded for; `null` where none may be added, as in a preview (P2-10) |
| `valueLabels` | `Record<string, string>` | The chosen people's and departments' names, by field key, for a draft being edited |
| `disabled` | `boolean` | |

Its logic is exported beside it and has no React in it:

- `dynamicFormSchema(t, definition, { complete })` is the Zod schema for `useApiForm`: a draft (`complete: false`) may leave required fields empty, a submission may not. It checks each value as the server does: numbers and amounts as decimal strings with their decimals and bounds (Arabic-Indic digits accepted), choices among the options, a date range in order, a required checkbox ticked. `dynamicApiFields(definition)` lists the paths for the API's field errors.
- `initialValues(definition, stored?, files?)` gives the starting values, with the stored request's files; `toRequestValues(definition, values)` gives the values to send: visible fields only, trimmed, empty ones left out, an off switch or checkbox kept.
- `walkFields`, `evaluate`, `checkValue`, `normalDecimal`, and `compareDecimals` are the steps the above are built from.

```tsx
const definition = parseFormDefinition(version.form_schema);
const { form, submitWith } = useApiForm({ schema: dynamicFormSchema(t, definition, { complete: true }), defaultValues: { values: initialValues(definition) }, apiFields: dynamicApiFields(definition) });
<DynamicForm definition={definition} control={form.control} sources={sources} />
```

### FormAnswers

**Purpose:** a form as somebody filled it in: each section with the values given, as a reader sees them, and the files. It reads them under the form's version that they were given in. A request's page, an approval, and an order of employee services show it (P3-12).

| Prop | Type | Notes |
|---|---|---|
| `filled` | `FilledForm` | `form`, `values`, `names` (of people and departments), and `files`, as the API's request has them |

## Layout

### ScreenContainer

**Purpose:** the frame of every screen: the backdrop, safe areas, the gutter, the keyboard, the header, and the `ConnectionBanner` under it. The content scrolls under the header and the floating navigation, and starts and ends clear of them.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `scroll` | `boolean` | `false` | Forms and long details scroll |
| `centered` | `boolean` | `false` | Sign-in and full-screen states |
| `inTabs` | `boolean` | `false` | A tab's screen: its content ends above the floating navigation |
| `list` | `boolean` | `false` | The content is one `DataList`, which scrolls under the glass by itself |
| `onRefresh` | `() => Promise<unknown>` | — | With `scroll`: pulling down asks for everything again |
| `header` | `ReactNode` | — | A tab's own header, such as `TabHeader`; it turns to glass over the content |
| `floating` | `ReactNode` | — | Over the content's end, which keeps clear of it: a `FloatingActionButton` |
| `footer` | `ReactNode` | — | Stays under the content and above the keyboard, such as an `ActionBar`. Its colour goes on under it, to the bottom edge |
| `title` | `string` | — | A pushed screen's title, with the way back (`ScreenHeader`, D-117) |
| `named` | `boolean` | `false` | With `scroll`: the content starts with the title itself, as an `IdentityHeader`, so the header has it only once that has scrolled away |
| `scrollKey` | `string \| number` | — | Back to the top when it changes, such as the tab or the step in view |

With `scroll`, it also brings a part of the screen into view when one asks through `useBringIntoView`: the first field a form finds wrong (`FormFieldAnchor`), or why it wasn't saved (`FormProblem`).

### ScreenHeader and GlassHeader

**Purpose:** the top of a screen. `ScreenHeader` is a pushed screen's: the way back, and the title in the middle. Opened from a link, with no screen before it, the way back is Home. `GlassHeader` is the surface under it and under a tab's header: clear at the start of the content, frosted glass once something scrolls under it. `ScreenContainer` places both, so a screen never does.

### GlassSurface

**Purpose:** frosted glass, and the only component that draws it (DESIGN_SYSTEM §11): Liquid Glass, a blur, or a nearly opaque surface, whichever the device does well and the user asked for.

| Prop | Type | Default | Notes |
|---|---|---|---|
| `level` | `'subtle' \| 'regular' \| 'strong'` | `regular` | `strong` shows the least through |
| `intensity`, `opacity` | `number` | The level's, `1` | The blur (1 to 100), and the layer over it (0 to 1) |
| `radius`, `padding` | tokens | `lg`, `none` | |
| `tint` | `'none' \| 'primary'` | `none` | A wash of the brand's color |
| `elevation` | `'none' \| 'floating'` | `none` | A soft shadow |
| `live` | `boolean` | `true` | Blurs what moves behind it. Each one costs a pass over the screen in every frame |
| `bar` | `boolean` | `false` | From edge to edge: a plain blur with a line under it |

### GlassBottomNav

**Purpose:** the app's floating navigation (DESIGN_SYSTEM §10). `TabsLayout` draws it once, from `useBottomNav`. `items` are the destinations, with their badges and what is read out; `action` is the button in the middle. `GlassBottomNavItem` and `GlassBottomNavAction` are its parts.

### ActionBar

**Purpose:** the sticky bar of one or two buttons under a form or detail screen. Pass it as `ScreenContainer`'s `footer`. The primary button goes last, so it sits at the end edge.

```tsx
<ScreenContainer scroll footer={<ActionBar><AppButton label={t('actions.cancel')} variant="secondary" onPress={cancel} /><AppButton label={t('actions.save')} onPress={submit} loading={saving} /></ActionBar>}>
```

### BottomSheet

**Purpose:** a sheet from the bottom edge for pickers, filters, and short action lists. It has a heading and a Close button, and follows the finger when it is pulled down. Tapping outside, the back button, the screen reader's escape gesture, or a choice also closes it.

| Prop | Type | Notes |
|---|---|---|
| `visible`, `onClose` | `boolean`, `() => void` | |
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

### AppModal

**Purpose:** a full screen for one focused task inside another, such as reading a barcode into a form (P6-04). What was entered below it stays. Close, the back button, or the screen reader's escape gesture leaves it. Its children are mounted only while it is open. A standard create or edit flow pushes a screen instead.

| Prop | Type | Notes |
|---|---|---|
| `visible`, `onClose` | `boolean`, `() => void` | |
| `title` | `string` | Translated; read out as a heading |
| `children` | `ReactNode` | |

### BarcodeCamera

**Purpose:** the camera that reads barcodes and QR codes, with its light (P6-04, D-164). It asks for the camera as it opens, and says what to do when that was refused or the camera doesn't work. No picture is taken or kept. Beside it, always offer to type the barcode.

| Prop | Type | Notes |
|---|---|---|
| `onScanned` | `(code: string) => void` | Only what can be a product's barcode. The camera goes on reading while it is shown, so show something else once a code has come |

`useBarcodeCamera(onScanned)` (`@/hooks/useBarcodeCamera`) holds its permission, light, and state.

### ChoiceSheet

**Purpose:** a short list of ways to go on, such as where to take a file from; one tap chooses (P2-10).

| Prop | Type | Notes |
|---|---|---|
| `visible`, `onClose`, `title`, `message` | | As `BottomSheet`, with an optional message |
| `choices` | `readonly SheetChoice[]` | `{ key, title, subtitle?, icon?, selected? }` |
| `onChoose` | `(key) => void` | |

### RevealSheet

**Purpose:** a number that is kept back, such as a bank account's, in full for as long as the sheet is open (P6-12; employees' before). It takes `title`, `value` (`null` keeps it closed), and `onClose`. `useReveal` (`@/hooks/useReveal`) asks first, fetches the number, and forgets it when the sheet closes; the API records who saw it.

### ReasonSheet

**Purpose:** an action that takes a reason or a comment, such as rejecting a request (P2-10). What the API refuses stays on the sheet.

| Prop | Type | Notes |
|---|---|---|
| `visible`, `onClose` | | |
| `title`, `message` | `string` | A question, and what happens and who reads the reason |
| `label`, `required` | `string`, `boolean` | The field's label, and whether it must be filled in |
| `confirmLabel`, `destructive` | `string`, `boolean` | A verb for the action |
| `maxLength` | `number` | What the API takes; 2000 by default (P3-09) |
| `onSubmit` | `(text: string \| null) => Promise<void>` | The trimmed text; the caller closes the sheet once it worked |

## Screen Shells (D-084)

Most administration screens are one of three shapes. Each shell shows `AccessDeniedScreen` without the grant and sends nothing; its screen hook passes `allowed` and runs its queries only when allowed.

### ListScreen

**Purpose:** a screen that is one server-paged list: the `DataList` with its search and every state, and "New …" floating over it for a user who may add one.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated |
| `allowed` | `boolean` | The grant to see the list |
| `create` | `{ label: string; onPress: () => void } \| null` | Shown only when given |
| …`DataList`'s props | | `query`, `renderItem`, `keyExtractor`, `search`, `empty`, … |

### FormScreen

**Purpose:** a screen that creates or edits one record: access denied; the record loading or failed (`QueryState`); then the fields, Save in the footer, the API's form error, and the record's other actions (`ActionList`) below.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated, such as "Edit branch" |
| `allowed` | `boolean` | The grant to create or edit |
| `loading` | query \| `null` | An edited record still loading or failed; the fields wait for it |
| `onSave`, `saving` | `() => void`, `boolean` | |
| `unsaved` | `boolean` | From `useApiForm`: something was entered and isn't sent yet, so leaving asks first |
| `saveLabel` | `string` | A verb instead of "Save" when the button does more than save, such as "Reverse", which posts an entry |
| `readOnly` | `boolean` | No Save, for a user who may read but not change; the fields take `editable={false}` or `disabled` |
| `formError` | `string \| null` | The error that names no field |
| `actions` | `readonly ActionItem[]` | Such as Deactivate |
| `children` | `ReactNode` | The fields |

`useRecordForm` (`@/hooks/useRecordForm`) gives a record's form its `screen` props: the route's id, the grant, the record loaded into the fields, and saving with the record's `version` through step-up. `permissions: null` is for a record of the user's own, which needs none.

### StepsScreen

**Purpose:** a long form in steps that is sent as one, such as onboarding (P3-03): where it stands, the step's fields, then Back and Next. Every step stays mounted, so going back loses nothing, files on their way included.

| Prop | Type | Notes |
|---|---|---|
| `title`, `allowed`, `formError` | | As `FormScreen` |
| `steps` | `readonly FormStep[]` | `{ key, title, content }` |
| `current` | `number` | Counted from 0 |
| `onBack`, `onNext` | `() => void` | `onNext` checks the step and goes on, or sends them all on the last one |
| `finishLabel` | `string` | What the last step's button does |
| `sending` | `boolean` | |

Give each step a form of its own (`useApiForm`), so that each is checked by itself. `useDiscardGuard(unsaved)` (`@/hooks/useDiscardGuard`) asks before the screen is left with entries, whichever way. It returns the function that lets the screen go once they are sent.

### UnsavedEntries

**Purpose:** asks "Leave without saving?" before its screen is left, for as long as it is drawn. `FormScreen` draws it while `unsaved`; a form built by hand does it itself: `{form.unsaved && <UnsavedEntries />}`. After an action that takes the record away, call `leaveWithoutAsking()` (`@/hooks/useDiscardGuard`) before navigating; `useStatusActions` and `useDeleteAction` already do.

### ProgressIndicator

**Purpose:** "Step 2 of 4: Contract" over a bar with a part for each step. Screen readers hear it when the step changes. `StepsScreen` draws it.

| Prop | Type | Notes |
|---|---|---|
| `step`, `count` | `number` | Counted from 1 |
| `title` | `string` | Translated: what the step is about |

### HubScreen

**Purpose:** a module's home that lists its sections, such as the audit trail's or the organization's settings. `useHubSections(links)` (`@/hooks/useHubSections`) keeps the links the user may open, each with the permissions that open it and, if it has one, its `module`, and says whether there is any.

| Prop | Type | Notes |
|---|---|---|
| `title`, `intro` | `string` | Translated |
| `allowed` | `boolean` | Whether any section is open to the user |
| `sections` | `readonly HubSection[]` | `{ key, title, icon, onPress, group? }`; sections with the same `group` stand under its heading (P2-10) |

### HubSections

**Purpose:** the sections of a hub without the screen around them, for a module's home that shows something else first, such as checking in (P3-07). `HubScreen` is made of it.

| Prop | Type | Notes |
|---|---|---|
| `sections` | `readonly HubSection[]` | As for `HubScreen` |

## Feedback

### ConnectionBanner

**Purpose:** a warning strip at the top of every screen while the device is offline, or while changes made on it haven't arrived (D-105, in place of `OfflineBanner`). `ScreenContainer` already includes it, so a screen never adds it.

With changes that wait or weren't accepted, it says how many, and pressing it opens the list of them (`/sync`). A change on its way for the first time isn't counted.

The app's providers call `useNetworkStatus()` (`@/api`) once, which tells TanStack Query when the network comes and goes. `useIsOnline()` reads that state. Unknown reachability counts as online: only a known loss is offline. Reads pause offline and resume on reconnecting. Writes fail at once with the network error instead of being held (D-081), except those of an approved offline workflow, which are sent with `sendOrKeep` (`@/offline`, D-105). `useWaitingChanges(lane)` gives a screen those of its own that haven't arrived, so that it can show them as done and say that they wait (P3-07).

**A record that is saved whole** is sent with `PUT`, and a later change of it takes the place of one that still waits (P3-11). `sendOrKeep` takes three more things for it: `answers`, the queries whose new data is the API's answer; `shown`, what the screen shows until then; and `about`, the date it is about, for the list of changes. `useKeptChange(lane, path)` gives the last change that waits, and one the user still has to decide about. After a `409`, the record is read again by itself.

**A record of which only a part is sent,** such as one line of a count, names it as `part` (P6-05, D-165): only a later change of the same part takes its place. `merges` puts what was accepted into a kept list, which is then asked for again the next time it is opened and not after each change. `named` is the record's name on the list of changes. `useKeptParts(path)` gives what the device still has, by part.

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

**Purpose:** a short success message at the top of the screen for 3.5 seconds (`TOAST_DURATION_MS`), on glass, with a short vibration, and announced to screen readers. A new message replaces the one on screen. It is never used for an error the user must act on, which stays on the screen. The app's providers mount `ToastProvider` once.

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

### BentoGrid and BentoCell

**Purpose:** cards of two sizes in rows of equal height, without holes: Home, Modules, and the quick actions. Two columns on a phone, and four on a tablet (`BENTO_COLUMNS`). Each child is a `BentoCell`; `wide` takes two columns. Empty slots are skipped.

### HeroCard, HeroTile, and HeroMessage

**Purpose:** the one card of a screen that stands out, on the brand's gradient: Home's overview, and the account on Profile. `HeroTile` is a figure on it and the way to what is behind it (`label`, `value` or `null` while it is on its way, `accessibilityLabel`, `onPress`). `HeroMessage` says why something isn't there, with Retry. On the card, text takes `theme.hero`'s colors.

### KPICard

**Purpose:** one figure that matters, on half of a `BentoGrid`, read out as one.

| Prop | Type | Notes |
|---|---|---|
| `label`, `value` | `string` | "My leave", "18.5 days"; the value formatted |
| `detail` | `string` | Under the figure: its period, or what it is of |
| `icon`, `tone` | | As `IconTile` |
| `children`, `note` | `ReactNode`, `string` | Under that, such as a `MeterBar` or `MiniBars`; and what it says, in words |
| `onPress` | `() => void` | |
| `query`, or `loading`, `error`, `onRetry` | | As `DashboardWidget` |

On Home: the open pipeline (`PipelineWidget`, crm) and the quotations awaiting an answer (`QuotationsWidget`, sales, D-132).

### ModuleCard and QuickActionButton

**Purpose:** the ways to a part of the app, as cards in a `BentoGrid`. `ModuleCard` has a title, what is in it in a few words (`about`), and its icon. `QuickActionButton` is something to start: an icon over a verb and its object.

### DashboardWidget

**Purpose:** one widget's frame. It has a heading with an icon (a button with a chevron when `onPress` opens the screen behind it), then a skeleton while `loading`, or the error with Retry, or the content. One widget failing leaves the rest of Home working.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | Translated |
| `icon` | `AppIconName` | |
| `onPress` | `() => void` | Opens the widget's screen from the heading |
| `query` | a TanStack Query result | The one request behind the content. It gives the skeleton, the error with Retry, and "This loads when you are back online." What was loaded stays if a later request fails (P3-12). `WidgetBody` draws these states, for `KPICard` too. |
| `loading` | `boolean` | With `error` and `onRetry`, for a widget with several requests |
| `error`, `onRetry` | `unknown`, `() => void` | The message comes from `apiErrorMessage` |

### DashboardRow

**Purpose:** one line of a widget that lists a few things, such as an announcement: a title and what there is to say about it. It is a button when it opens something (P3-12).

| Prop | Type | Notes |
|---|---|---|
| `title`, `detail` | `string` | Read out together |
| `onPress` | `() => void` | |

### Adding a Widget

A widget is added to Home's registry (`features/home/constants/homeWidgets.ts`), `wide` unless it is a single figure, with its requirement: permissions, a module (which must be on), a flag (D-083), or `own`, records of the user's own work, which an account that is no employee's has none of (P3-12). A widget never returns nothing: Home decides first, so no place stays empty. Widgets used only by one feature stay in that feature.

## Charts (D-118)

For figures from the API only: never sample data, and never a zero for what isn't known (DESIGN_SYSTEM §9).

| Component | Purpose | Props |
|---|---|---|
| `BarChart` | One figure over time. Each bar can be pressed, and read out, for its own figure. Time runs left to right in Arabic too. | `bars`: `{ key, label, value, detail }`, where a `value` of `null` is a gap and `detail` the whole of it in words; `caption` |
| `SegmentedBar` | One whole in its parts, each with its name and count | `parts`: at most six of `{ key, label, count, tone }`, in a fixed order |
| `ProgressRing` | A share, as a ring. Decorative. | `share` (0 to 1), `onHero`, `children` in its middle |
| `MeterBar` | A share of a limit, as a bar. Decorative. | `share` |
| `MiniBars` | The shape of a few figures on a `KPICard`. Decorative. | `values`, with `null` for nothing known |
| `TrendText` | A figure against the period before. Only with data for both. | `direction`, `label` |

```tsx
<BarChart caption={t('attendance.hours.last7')} bars={days.map((day) => ({ key: day.date, label: day.short, value: day.minutes, detail: day.detail }))} />
```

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

### SkeletonLoader and SkeletonBlock

**Purpose:** what is loading, in its own shape. `SkeletonBlock` is one grey shape (`shape`: `line`, `metric`, `icon`, or `area`; `width`; `onHero`). `SkeletonLoader` goes around all of them: it waits 300 ms, lets one band of light pass over them, and is read out as "Loading". `RecordSkeleton` is a record's details, which `QueryState` shows.

### ListSkeleton

**Purpose:** placeholder rows in the shape of a list's cards while it loads, in a `SkeletonLoader`. `DataList` uses it.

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

**Purpose:** a failed request. It shows the API's message (`apiErrorMessage`), a Retry when `onRetry` is given, and the request id as a reference. A network failure or timeout shows the offline title and icon. A record that isn't there, or that the API keeps from the user (`404`), says "Not found", with no Retry, as trying again can't help. It never shows stale or invented data in place of the answer.

| Prop | Type | Notes |
|---|---|---|
| `error` | `unknown` | Usually an `ApiError` |
| `onRetry` | `() => void` | Optional |

### AccessDeniedState

**Purpose:** the user lacks the permission for this screen. No action: asking for access is a request. `PermissionGuard` shows it.

### QueryState

**Purpose:** what a screen shows until its record arrives: offline, the API's error with Retry, or loading. A detail or form screen renders it while its query has no data.

| Prop | Type | Notes |
|---|---|---|
| `query` | `UseQueryResult` (its `isPending`, `fetchStatus`, `error`, `refetch`) | |

### AccessDeniedScreen

**Purpose:** a pushed screen the user may not open, such as one reached from a link: `AccessDeniedState` under the screen's title. The shells use it; a screen built by hand returns it when its hook says `allowed` is false.

| Prop | Type | Notes |
|---|---|---|
| `title` | `string` | The screen's title, translated |

### UpgradeRequiredState

**Purpose:** the API refused this app version (`426`); nothing works until the app is updated.

## Not Built Yet

These parts of the SCREEN_INVENTORY §5 set wait for the first screen that needs them (D-002, D-081): `FilterSheet`. Lines and pies wait too: nothing in the API needs them yet. The employee and organization selectors are `RecordPicker` with a feature's `RecordSource` (D-084).

## Related: Permission Components

These live in `@/permissions`, not here, because they read the session (D-080):

- `CanAccess` shows its children only with the permissions (`permission`, `anyOf`, `allOf`), else its `fallback`.
- `PermissionGuard` puts a whole screen behind permissions, with the loading, offline, error, and access-denied states.
- `usePermissions()` gives `can`, `meets`, and `scopeOf` for logic in hooks.

## Related: Data and Theme Helpers (D-084)

- **`resourceApi(path, sort)`** (`@/api`) gives a resource's `list`, `get`, `create`, `update`, `remove`, and `act` (`POST /{id}/actions/{action}` with the version).
- **`resourceQueries(name, api)`** gives its query keys, `useList`, `useOne`, `useCount` (how many match, for a figure; the API has to allow `include_total`), and a `RecordSource` for `RecordPicker`.
- **`fetchAllPages`** follows the cursor for a list wanted whole, such as the permission catalogue.
- **`useStepUpMutation(send, refreshKeys)`** (`@/hooks/useStepUpMutation`) runs an administrator's change through step-up, then refreshes the queries it touches, whether it worked or failed.
- **`useModuleTitle()`** (`@/hooks/useModuleTitle`) names a module from `modules.<id>.title`, or shows its id.
- **`ThemePreview`** (`@/theme`) draws its children in a given appearance and brand, such as the branding screen's preview, without logging rejected colours.

## Related: Actions and Navigation (P2-10, D-096)

- **`useRecordAction(send, refreshKeys)`** (`@/hooks/useRecordAction`) is the way to act on a record: `run({ send, confirm?, done })` asks first when told to, sends it once, refreshes the queries, and says in a toast that it worked or why it didn't. It resolves `true` only when it worked. `send` is plain data: a repeat of the same carries the same `Idempotency-Key` (`useActionKey`).
- **`apiProblemMessage(error, t)`** (`@/api`) is the API's message with its first detail.
- **`useContractOffer()`** (`@/hooks/useContractOffer`) gives "Make a contract" for an accepted quotation or a won tender, `offer({ quotationId })` or `offer({ tenderId })`, to whoever may make one while contracts are on (P4-10, D-131). It is shared because sales and tenders may not reach the contracts feature.
- **`useProjectOffer()`** (`@/hooks/useProjectOffer`) gives "Start its project" for an active contract, `offer(contractId)`, to whoever may start one while projects are on (P5-04, D-139). It is shared because contracts may not reach the projects feature.
- **`changedPart(parts, before, id?)`** (`@/utils/changedPart`) finds the part that a change made or changed, where the API answers with all of a record's parts, such as a contract's milestones or a project's members (D-130, D-139).
- **`knownIcon(name, fallback)`** (`@/constants/icons`) takes an icon from the API only when the app has it (P3-12).
- **`filesAs(field)`** (`@/validation/uploads`), with `withRenamedFields`, puts the API's errors about `file_ids` on the form's own field. `MAX_FILES` is the most files that a record takes (P3-12).
- **`filesApi`** (`@/api`) uploads a file for a purpose and gives its short-lived download URL.
- **`TabHeader`** (`@/navigation/TabHeader`) is the top of a tab's screen: its title, and the search through everything where it is on. **`ActivityHeader`** is that of Activity, with its two lists as titles side by side.
- **`appLinkRoute(link)`** (`@/navigation/appLinks`) turns a link from the API into a route, or `null` for one that isn't allowlisted; **`recordRoute(type, id)`** does the same for a record named by its type.
- **`useRecordOption()`** and **`useRecordKindTitle()`** (`@/hooks`) name a record in a picker, and a kind of record.
- **`wallTimeOf`, `instantOf`, and `addDays`** (`@/utils/zonedTime`) turn instants into the user's clock and back.

## Related: Records Sent for Approval (D-107, D-108)

For a module's own records that an employee sends and somebody decides, such as corrections, overtime, and leave. They are in `@/features/approvals`:

- **`SentRecordList`** is the whole list screen: one's own and everybody's as tabs, the search, the status filter, and each record with where it stands. The module gives the two lists, what a row says, and where it leads.
- **`useSentRecord({ record, withdraw, refresh, onChange })`** with **`SentRecordOutcome`** is the end of a record's page: who decides, what happened, changing one that was returned, and withdrawing it. `more` adds the module's own actions.
- **`useRequestTypeChoice(entityType, needed)`** with **`RequestTypeField`** asks for the request type only when the organization has several. `isLoading` says that this isn't known yet, for a page that sends with one press.
- A record can have statuses of its own (`statuses` of the list), and can be changed on its page itself: then `useSentRecord` gets no `onChange` (P3-11).
- `RECORD_TEXT_MAX` is the longest reason or comment that such a record keeps.

In tests, `@tests/utils/approvals` has an approval in each status (`syntheticApproval`).

## Related: A Record's Documents (D-125)

For another module's record that keeps documents of the library, such as a customer or an opportunity. They are in `@/features/documents`:

- **`RecordDocuments`** with `record: { type, id, canChange }` is the section on the record's page: the documents, opening one, "Add a document" for whoever may change the record, and taking one off with a swipe, after confirming. `type` is the record type that the module registered with the API, such as `crm.customer`, and `canChange` what the API said of the record (`can_update`). Nothing shows while the documents module is off.
- Adding one opens `/documents/link` with `recordType` and `recordId`: a document of the library, or a new one. The upload form takes the same two parameters, sends `link`, and goes back to the record once saved.
- **`DocumentRow`** takes `swipe`, a `SwipeAction` of `ListItem`.

## Related: Days and Months in Words (P3-09)

- **`useFormatters().days('1.50')`** says "1.5 days" from the API's decimal text, and **`months(6)`** "6 months", with Arabic's own words for two and for few. `days` takes `{ signed: true }` where it says what was added.
- **`useMonthNames()`** (`@/localization`) gives the twelve months' names, such as for choosing one.
- **`plainDecimal` and `isZeroDecimal`** (`@/utils/decimals`) read the API's decimals as text, without making floats of them. `subtractDecimals` takes one from another in the same way (P6-05).
- **`DepartmentPicker`** and **`useDepartmentFilter`** narrow a list to a department.
- **`useDayTitle()`** (`@/hooks`) names a day with its weekday, "Sun, 6 Dec 2026", where a row stands for a day (P3-11).
- **`useAttendedMinutes(employeeId, first, last)`** (`@/features/attendance`) says how long somebody was at work on each day of a period, for another module to show beside its own figures (P3-11).

## Related: Motion, Touch, and the Screen's Frame (D-115 to D-119)

- **`haptics`** (`@/utils/haptics`): `select`, `open`, and `success` (DESIGN_SYSTEM §12).
- **`useSlidingPill`** slides the mark behind the chosen one of several equal parts in a row, and **`useSheetDrag`** moves a sheet with the finger.
- **`useGlassKind`** says how the device draws glass, and **`useReduceTransparency`** whether the user wants less of it.
- **`useScreenFrame`**, **`useListFrame`**, and **`useScreenScroll`** give what a screen's content keeps clear of, and how far it has scrolled. `ScreenContainer` and `DataList` use them; a screen doesn't.
- **`useMomentText()`** says when something happened, "Today, 10:15" or its date. **`useMinute(running)`** is the time now, kept up to the minute.
- **`useQuickActions()`** and **`QuickActionsRow`** (`@/features/quick-actions`): what the user may start from anywhere. A module adds an entry to `QUICK_ACTIONS`.
- **`LineAmount`** and **`EntryOutcome`** (in the `finance` feature) put a ledger's amounts in a column at the end edge.
