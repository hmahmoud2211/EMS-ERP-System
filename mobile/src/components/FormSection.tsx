import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { SectionHeader } from './SectionHeader';

export interface FormSectionProps {
  /** Translated; a section without one is a group of fields alone. */
  title?: string;
  children: ReactNode;
}

/** A titled group of fields in a longer form (DESIGN_SYSTEM §9). */
export function FormSection({ title, children }: FormSectionProps) {
  const styles = useStyles();
  return (
    <View style={styles.section}>
      {title && <SectionHeader title={title} />}
      {children}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  section: { gap: spacing.md },
}));
