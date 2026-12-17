import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable } from 'react-native';

import type { ListSort } from '@/hooks/useListSort';
import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';
import { ChoiceSheet } from './ChoiceSheet';

/** The order of a list (`useListSort`), and the sheet that changes it. */
export function SortButton({ choices, chosen, choose }: ListSort) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { colors, spacing } = useTheme();
  const [open, setOpen] = useState(false);
  return (
    <>
      <Pressable
        onPress={() => setOpen(true)}
        accessibilityRole="button"
        accessibilityLabel={t('forms.selectLabel', {
          label: t('sort.title'),
          value: t(chosen.label),
        })}
        // Drawn lower than a touch target, between the filters and the rows.
        hitSlop={spacing.md}
        style={({ pressed }) => [styles.button, pressed && styles.pressed]}
      >
        <AppIcon name="sort-variant" size="sm" color={colors.primary} />
        <AppText variant="label" tone="link">
          {t(chosen.label)}
        </AppText>
      </Pressable>
      <ChoiceSheet
        visible={open}
        onClose={() => setOpen(false)}
        title={t('sort.title')}
        choices={choices.map(({ key, label }) => ({
          key,
          title: t(label),
          selected: key === chosen.key,
        }))}
        onChoose={(key) => {
          setOpen(false);
          choose(key);
        }}
      />
    </>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  button: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  pressed: { opacity: layout.opacity.pressed },
}));
