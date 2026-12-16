import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { SectionHeader } from '@/components';
import { createStyles } from '@/theme';

import type { Stay } from '../api/attendanceApi';
import { StayCard } from './StayCard';

export interface StayCardsProps {
  /** Translated: "Check-ins and check-outs", or what a correction replaced. */
  title: string;
  stays: readonly Stay[];
}

/** A day's check-ins with their check-outs; nothing at all without any. */
export function StayCards({ title, stays }: StayCardsProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  if (stays.length === 0) return null;
  return (
    <View style={styles.group}>
      <SectionHeader title={title} />
      {stays.map((stay, index) => (
        <StayCard
          key={stay.id}
          stay={stay}
          title={stays.length > 1 ? t('attendance.stays.number', { number: index + 1 }) : undefined}
        />
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({ group: { gap: spacing.sm } }));
