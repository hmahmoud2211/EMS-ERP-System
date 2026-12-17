import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppTextInput } from './AppTextInput';

export interface SearchBarProps {
  value: string;
  onChangeText: (text: string) => void;
  /** Translated, such as "Search users". Also the field's accessible name. */
  placeholder: string;
  /** Ready to type at once, on a screen that is only a search. */
  autoFocus?: boolean;
}

/**
 * A search field with a clear button. The screen debounces the value (`useDebouncedValue`,
 * 300 ms) and searches on the server (DESIGN_SYSTEM §9). It fills the width it is given: a screen
 * has its gutter, and a sheet adds its own.
 */
export function SearchBar({ value, onChangeText, placeholder, autoFocus }: SearchBarProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { spacing } = useTheme();
  return (
    <View style={styles.bar} accessibilityRole="search">
      <View style={styles.icon} pointerEvents="none">
        <AppIcon name="magnify" />
      </View>
      <AppTextInput
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        accessibilityLabel={placeholder}
        autoFocus={autoFocus}
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="search"
        style={styles.input}
      />
      {value.length > 0 && (
        <Pressable
          onPress={() => onChangeText('')}
          accessibilityRole="button"
          accessibilityLabel={t('actions.clearSearch')}
          style={styles.clear}
          hitSlop={spacing.xs}
        >
          <AppIcon name="close-circle" />
        </Pressable>
      )}
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, iconSize, layout }) => ({
  bar: { justifyContent: 'center' },
  icon: { position: 'absolute', start: spacing.lg, zIndex: 1 },
  input: {
    paddingStart: spacing.lg + iconSize.md + spacing.sm,
    paddingEnd: layout.minTouchTarget,
    borderRadius: radius.pill,
    borderColor: colors.border,
  },
  clear: {
    position: 'absolute',
    end: spacing.xs,
    width: layout.minTouchTarget,
    height: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
}));
