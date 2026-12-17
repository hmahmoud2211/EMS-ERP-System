import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard } from '@/components';
import { ROUTES } from '@/config/routes';

import { usePipelineFigures } from '../hooks/usePipelineFigures';

/** On Home, for whoever sees the CRM: how much is open in the pipeline, and what it is worth. */
export function PipelineWidget() {
  const { t } = useTranslation();
  const { query, count, worth } = usePipelineFigures();
  return (
    <KPICard
      label={t('crm.widgets.open')}
      icon="bullseye-arrow"
      tone="warning"
      value={count}
      detail={worth ?? undefined}
      onPress={() => router.push(ROUTES.pipeline)}
      query={query}
    />
  );
}
