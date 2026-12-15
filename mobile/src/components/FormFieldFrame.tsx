import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { FormErrorMessage } from './FormErrorMessage';

export interface FormFieldFrameProps {
  /** Translated. The control inside reads it out, so screen readers skip it here. */
  label: string;
  required?: boolean;
  /** Translated; replaces the helper while the field is invalid. */
  error?: string;
  helper?: string;
  children: ReactNode;
}

/** A form control's frame (DESIGN_SYSTEM §9): the label above it, the error or helper below. */
export function FormFieldFrame({
  label,
  required = false,
  error,
  helper,
  children,
}: FormFieldFrameProps) {
  const styles = useStyles();
  return (
    <View style={styles.field}>
      <AppText
        variant="label"
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
      >
        {required ? `${label} *` : label}
      </AppText>
      {children}
      {error ? (
        <FormErrorMessage message={error} />
      ) : (
        helper && (
          <AppText variant="caption" tone="secondary">
            {helper}
          </AppText>
        )
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  field: { gap: spacing.xs },
}));
