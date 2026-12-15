import { Text, type TextProps } from 'react-native';

import { isolateLtr } from '@/localization';
import { createStyles } from '@/theme';

interface LtrTextProps extends Omit<TextProps, 'children'> {
  /** A code, email, URL, phone, IBAN, or document number: always read left to right. */
  children: string;
}

/** Keeps left-to-right values in order inside Arabic text (DESIGN_SYSTEM §7). */
export function LtrText({ children, style, ...props }: LtrTextProps) {
  const styles = useStyles();
  return (
    <Text {...props} style={[styles.ltr, style]}>
      {isolateLtr(children)}
    </Text>
  );
}

const useStyles = createStyles(() => ({
  ltr: { writingDirection: 'ltr' },
}));
