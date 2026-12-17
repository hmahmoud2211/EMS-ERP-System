import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { AppButton, AppText, ErrorState, ListSkeleton } from '@/components';
import { useFormatters } from '@/localization';

import type { OpportunityListItem } from '../api/crmApi';
import type { StageSummary } from '../api/setUpApi';
import { opportunities } from '../hooks/useCrmQueries';
import { useOpportunityRow } from '../hooks/useOpportunityRow';
import { PipelineCard } from './PipelineCard';

/** The cards that a column starts with. */
const SHOWN = 10;

export interface StageColumnProps {
  stage: StageSummary;
  /** How many are in it in all. */
  holds: number;
  filters: ListFilters;
  moveOf: (card: OpportunityListItem) => (() => void) | null;
  showAll: () => void;
}

/** The first opportunities of a stage: of an open one, those that close the soonest. */
export function StageColumn({ stage, holds, filters, moveOf, showAll }: StageColumnProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const describe = useOpportunityRow();
  const sort = stage.outcome === 'open' ? 'expected_close_on' : '-updated_at';
  const query = opportunities.useList('', holds > 0, {
    ...filters,
    stage_id: stage.id,
    sort,
    limit: SHOWN,
  });
  if (holds === 0) return <AppText tone="secondary">{t('crm.pipeline.emptyStage')}</AppText>;
  if (query.items.length === 0) {
    return query.isError ? (
      <ErrorState error={query.error} onRetry={() => void query.refetch()} />
    ) : (
      <ListSkeleton rows={Math.min(holds, 2)} />
    );
  }
  const cards = query.items.slice(0, SHOWN);
  return (
    <>
      {cards.map((card) => (
        <PipelineCard key={card.id} item={describe(card)} onMove={moveOf(card)} />
      ))}
      {holds > cards.length && (
        <AppButton
          label={t('crm.pipeline.showAll', { count: format.number(holds) })}
          onPress={showAll}
          variant="tertiary"
        />
      )}
    </>
  );
}
