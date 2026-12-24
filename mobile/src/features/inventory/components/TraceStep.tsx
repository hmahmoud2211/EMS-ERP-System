import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppText, TimelineItem } from '@/components';
import { createStyles } from '@/theme';

import type { TraceStepText } from '../hooks/useSerialScreen';

/** One step of an item's way through the warehouses, with the operation that took it. */
export function TraceStep({ step, last }: { step: TraceStepText; last: boolean }) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <TimelineItem icon={step.icon} last={last}>
      <AppText variant="bodyStrong">{step.title}</AppText>
      <AppText>{step.way}</AppText>
      <AppText variant="caption" tone="secondary">
        {step.when}
      </AppText>
      <View style={styles.operation}>
        <AppButton
          label={step.operation}
          accessibilityHint={t('inventory.serials.openOperation')}
          onPress={step.open}
          variant="tertiary"
        />
      </View>
    </TimelineItem>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  // Its text in line with the lines above, whatever the button's own padding.
  operation: { alignSelf: 'flex-start', marginStart: -spacing.sm },
}));
