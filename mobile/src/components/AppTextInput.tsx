import { type ComponentRef, type Ref, useState } from 'react';
import { TextInput, type TextInputProps } from 'react-native';
import Animated from 'react-native-reanimated';

import { createStyles, useTheme } from '@/theme';

// The border and the halo fade in and out, with the device's reduced motion respected.
const AnimatedTextInput = Animated.createAnimatedComponent(TextInput);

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
  onFocus,
  onBlur,
  ...props
}: AppTextInputProps) {
  const styles = useStyles();
  const { colors, layout } = useTheme();
  const [focused, setFocused] = useState(false);
  return (
    <AnimatedTextInput
      ref={ref}
      editable={editable}
      placeholderTextColor={colors.textSecondary}
      selectionColor={colors.primary}
      maxFontSizeMultiplier={layout.maxFontScale.default}
      accessibilityState={{ disabled: !editable }}
      // A long email says there is more of it: iOS would break the line and show its first half.
      lineBreakModeIOS={props.multiline ? undefined : 'tail'}
      {...props}
      onFocus={(event) => {
        setFocused(true);
        onFocus?.(event);
      }}
      onBlur={(event) => {
        setFocused(false);
        onBlur?.(event);
      }}
      style={[
        styles.input,
        props.multiline && styles.multiline,
        ltr && styles.ltr,
        focused && styles.focused,
        invalid && styles.invalid,
        !editable && styles.disabled,
        style,
      ]}
    />
  );
}

const useStyles = createStyles(
  ({ colors, status, typography, spacing, radius, layout, direction, motion, focusHalo }) => ({
    input: {
      ...typography.body,
      // On one line, iOS sets the text at the bottom of its line height, off the icon beside it.
      lineHeight: undefined,
      minHeight: layout.controlHeight,
      paddingHorizontal: spacing.lg,
      paddingVertical: spacing.sm,
      borderWidth: layout.borderWidth.thin,
      borderColor: colors.borderStrong,
      borderRadius: radius.md,
      backgroundColor: colors.surfaceElevated,
      color: colors.textPrimary,
      // Under its label. Not 'auto': in a field, iOS takes that as the left in both directions.
      textAlign: direction === 'rtl' ? 'right' : 'left',
      transitionProperty: 'borderColor',
      transitionDuration: motion.duration.fast,
    },
    multiline: {
      minHeight: layout.controlHeight * 2,
      paddingVertical: spacing.md,
      lineHeight: typography.body.lineHeight,
    },
    ltr: { writingDirection: 'ltr' },
    // The focus ring (DESIGN_SYSTEM §8); an error keeps its danger border while focused.
    focused: { borderColor: colors.focusRing, boxShadow: focusHalo },
    invalid: { borderColor: status.danger.fg },
    disabled: { backgroundColor: colors.surfaceMuted, color: colors.textDisabled },
  }),
);
