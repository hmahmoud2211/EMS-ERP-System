import { isolateLtr } from '@/localization';
import { createStyles } from '@/theme';

import { AppText, type AppTextProps } from './AppText';

export interface LtrTextProps extends Omit<AppTextProps, 'children'> {
  /** A code, email, URL, phone, IBAN, or document number: always read left to right. */
  children: string;
}

/** Keeps left-to-right values in order inside Arabic text (DESIGN_SYSTEM §7). `selectable`, it is
 * there to copy, so without the invisible marks, which another app may take as part of it. */
export function LtrText({ children, style, ...props }: LtrTextProps) {
  const styles = useStyles();
  return (
    <AppText {...props} style={[styles.ltr, style]}>
      {props.selectable ? children : isolateLtr(children)}
    </AppText>
  );
}

const useStyles = createStyles(() => ({
  ltr: { writingDirection: 'ltr' },
}));
