import { useTranslation } from 'react-i18next';

import { AppButton, AppText, TimelineItem } from '@/components';

import type { TraceStepText } from '../hooks/useSerialScreen';

/** One step of an item's way through the warehouses, with the operation that took it. */
export function TraceStep({ step, last }: { step: TraceStepText; last: boolean }) {
  const { t } = useTranslation();
  return (
    <TimelineItem icon={step.icon} last={last}>
      <AppText variant="bodyStrong">{step.title}</AppText>
      <AppText>{step.way}</AppText>
      <AppText variant="caption" tone="secondary">
        {step.when}
      </AppText>
      <AppButton
        label={step.operation}
        accessibilityHint={t('inventory.serials.openOperation')}
        onPress={step.open}
        variant="tertiary"
      />
    </TimelineItem>
  );
}
