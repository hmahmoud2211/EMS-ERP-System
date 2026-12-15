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

### LtrText

**Purpose:** shows a value that is always read left to right, such as a code, email, URL, phone number, IBAN, serial number, or document number, without its characters being reordered inside Arabic text (DESIGN_SYSTEM §7).

It sets `writingDirection: 'ltr'` and wraps the value in Unicode isolates (U+2066 … U+2069). The line still aligns to the start edge of the current direction.

**Props:** every React Native `Text` prop, except that `children` must be a single string.

| Prop | Type | Notes |
|---|---|---|
| `children` | `string` | The value. It is shown as given: translate or format it first. |
| `style` | `StyleProp<TextStyle>` | Added after the left-to-right style, for typography and colour from the theme. |

**Usage:**

```tsx
import { LtrText } from '@/components';

<LtrText style={styles.value} accessibilityLabel={t('profile.email')}>
  {user.email}
</LtrText>;
```

**Related:**

- `isolateLtr(text)` and `isolateRtl(text)` from `@/localization`, for values built into a longer translated string.
- The formatters from `useFormatters()`: money, numbers, and dates in the user's language and digit style.
