import { Children, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, SectionHeader } from '@/components';
import { createStyles } from '@/theme';

export interface ProfileSectionProps {
  /** Translated, such as "Contracts". */
  title: string;
  /** Translated: what it says while there is none. */
  empty: string;
  /** For whoever may add one; `label` says what, such as "Add a contract". */
  add?: { label: string; onPress: () => void };
  /** A card or a group of rows for each. */
  children: ReactNode;
}

/** One kind of an HR record's parts, under its heading, with a way to add another. */
export function ProfileSection({ title, empty, add, children }: ProfileSectionProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.section}>
      <SectionHeader
        title={title}
        action={
          add && { label: t('actions.add'), accessibilityLabel: add.label, onPress: add.onPress }
        }
      />
      {Children.toArray(children).length > 0 ? (
        children
      ) : (
        <AppText tone="secondary">{empty}</AppText>
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  section: { gap: spacing.sm },
}));
