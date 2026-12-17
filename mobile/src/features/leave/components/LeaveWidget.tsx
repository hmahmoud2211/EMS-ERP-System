import { useTranslation } from 'react-i18next';

import { AppText, KPICard, MeterBar } from '@/components';

import { useLeaveWidget } from '../hooks/useLeaveWidget';

/** On Home: what is left of the user's own leave. */
export function LeaveWidget() {
  const { t } = useTranslation();
  const { query, value, detail, share, others, open } = useLeaveWidget();
  return (
    <KPICard
      label={t('leave.widgets.mine')}
      icon="beach"
      tone="success"
      value={value}
      detail={detail}
      note={others.join(t('app.listSeparator'))}
      onPress={open}
      query={query}
    >
      {share !== null && <MeterBar share={share} />}
      {others.map((line) => (
        <AppText key={line} variant="caption" tone="secondary">
          {line}
        </AppText>
      ))}
    </KPICard>
  );
}
