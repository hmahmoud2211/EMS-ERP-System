import type { ComponentRef, Ref } from 'react';
import { TextInput, type TextInputProps } from 'react-native';

import { createStyles, useTheme } from '@/theme';

export interface AppTextInputProps extends TextInputProps {
  ref?: Ref<ComponentRef<typeof TextInput>>;
  invalid?: boolean;
  /** Emails, codes, and numbers always read left to right (DESIGN_SYSTEM §7). */
  ltr?: boolean;
}

/** A themed text field. Forms use `FormTextField`, which adds the label and the error. */
export function AppTextInput({
  ref,
  invalid = false,
  ltr = false,
  editable = true,
  style,
  ...props
}: AppTextInputProps) {
  const styles = useStyles();
  const { colors, layout } = useTheme();
  return (
    <TextInput
      ref={ref}
      editable={editable}
      placeholderTextColor={colors.textSecondary}
      maxFontSizeMultiplier={layout.maxFontScale.default}
      accessibilityState={{ disabled: !editable }}
      {...props}
      style={[
        styles.input,
        ltr ? styles.ltr : styles.auto,
        invalid && styles.invalid,
        !editable && styles.disabled,
        style,
      ]}
    />
  );
}

const useStyles = createStyles(({ colors, status, typography, spacing, radius, layout }) => ({
  input: {
    ...typography.body,
    minHeight: layout.minTouchTarget,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.borderStrong,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    color: colors.textPrimary,
  },
  auto: { textAlign: 'auto' },
  ltr: { writingDirection: 'ltr', textAlign: 'auto' },
  invalid: { borderColor: status.danger.fg, borderWidth: layout.borderWidth.focus },
  disabled: { backgroundColor: colors.surfaceMuted, color: colors.textDisabled },
}));
