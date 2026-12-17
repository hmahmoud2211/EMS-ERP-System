import { View } from 'react-native';

import { createStyles, type ToneColors, useTheme } from '@/theme';

import { AppButton } from './AppButton';
import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export type NoticeTone = 'info' | 'warning';

export interface NoticeCardProps {
  /** Translated, short: "Set up two-step verification". */
  title: string;
  /** Translated: what happens and why. */
  message: string;
  tone?: NoticeTone;
  /** The one thing to do about it. */
  action?: { label: string; onPress: () => void };
}

const ICONS = { info: 'information-outline', warning: 'alert-circle-outline' } as const;

/**
 * Something the user should know or do, in a status tone with an icon, never colour alone
 * (DESIGN_SYSTEM §9). The title is a header, so screen readers can jump to it.
 */
export function NoticeCard({ title, message, tone = 'info', action }: NoticeCardProps) {
  const styles = useStyles();
  const { status } = useTheme();
  return (
    <View style={[styles.card, styles[tone]]}>
      <View style={styles.heading}>
        <AppIcon name={ICONS[tone]} size="lg" color={status[tone].fg} />
        <AppText variant="bodyStrong" accessibilityRole="header" style={styles.title}>
          {title}
        </AppText>
      </View>
      <AppText>{message}</AppText>
      {action && (
        <View style={styles.action}>
          <AppButton label={action.label} onPress={action.onPress} variant="secondary" />
        </View>
      )}
    </View>
  );
}

function surface({ bg, border }: ToneColors) {
  return { backgroundColor: bg, borderColor: border };
}

const useStyles = createStyles(({ spacing, radius, layout, status }) => ({
  card: {
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
  },
  info: surface(status.info),
  warning: surface(status.warning),
  heading: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
  action: { alignItems: 'flex-start' },
}));
