import { Text, type TextProps } from 'react-native';

import { createStyles, type TypeStyle, useTheme } from '@/theme';

export type TextTone = 'primary' | 'secondary' | 'inverse' | 'onPrimary' | 'danger' | 'link';

export interface AppTextProps extends TextProps {
  variant?: TypeStyle;
  tone?: TextTone;
  /** `start` follows the text's own direction; `center` for empty and error states. */
  align?: 'start' | 'center';
}

/** All text in the app: the theme's type scale, colours, and font-scaling limit. */
export function AppText({
  variant = 'body',
  tone = 'primary',
  align = 'start',
  style,
  ...props
}: AppTextProps) {
  const styles = useStyles();
  const { layout } = useTheme();
  return (
    <Text
      maxFontSizeMultiplier={layout.maxFontScale.default}
      {...props}
      style={[styles[variant], styles[tone], align === 'center' && styles.center, style]}
    />
  );
}

const useStyles = createStyles(({ typography, colors, status }) => ({
  ...typography,
  primary: { color: colors.textPrimary },
  secondary: { color: colors.textSecondary },
  inverse: { color: colors.textInverse },
  onPrimary: { color: colors.onPrimary },
  danger: { color: status.danger.fg },
  link: { color: colors.primary },
  center: { textAlign: 'center' },
}));
