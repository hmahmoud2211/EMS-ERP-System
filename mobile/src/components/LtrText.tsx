import { isolateLtr } from '@/localization';
import { createStyles } from '@/theme';

import { AppText, type AppTextProps } from './AppText';

export interface LtrTextProps extends Omit<AppTextProps, 'children'> {
  /** A code, email, URL, phone, IBAN, or document number: always read left to right. */
  children: string;
}

/** Keeps left-to-right values in order inside Arabic text (DESIGN_SYSTEM §7). */
export function LtrText({ children, style, ...props }: LtrTextProps) {
  const styles = useStyles();
  return (
    <AppText {...props} style={[styles.ltr, style]}>
      {isolateLtr(children)}
    </AppText>
  );
}

const useStyles = createStyles(() => ({
  ltr: { writingDirection: 'ltr' },
}));
