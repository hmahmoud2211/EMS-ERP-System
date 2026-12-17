import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { MonthList } from '@/components';

import { usePipelineCalendar } from '../hooks/usePipelineCalendar';
import { OpportunityRow } from './OpportunityRow';

/** A month of what is expected to close, and under it what closes on the chosen day. */
export function PipelineCalendar({ filters }: { filters: ListFilters }) {
  const { t } = useTranslation();
  const { month, row } = usePipelineCalendar(filters);
  return (
    <MonthList
      {...month}
      keyExtractor={(opportunity) => opportunity.id}
      renderItem={(opportunity) => <OpportunityRow item={row(opportunity)} />}
      empty={{ title: t('crm.pipeline.emptyDay'), icon: 'bullseye-arrow' }}
    />
  );
}
