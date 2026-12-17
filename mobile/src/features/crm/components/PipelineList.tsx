import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { DataList, FilterBar } from '@/components';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';

import { opportunities } from '../hooks/useCrmQueries';
import { useOpportunityRow } from '../hooks/useOpportunityRow';
import { useStageChoices } from '../hooks/useStageChoices';
import { OpportunityRow } from './OpportunityRow';

export interface PipelineListProps {
  filters: ListFilters;
  stage: { value: string | null; onChange: (stageId: string | null) => void };
}

/** The opportunities one under the other, to search, and to sort by when they close. */
export function PipelineList({ filters, stage }: PipelineListProps) {
  const { t } = useTranslation();
  const search = useListSearch();
  const describe = useOpportunityRow();
  const stages = useStageChoices();
  const { sort, filters: order } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'closing', label: 'sort.closing', sort: 'expected_close_on' },
    { key: 'likeliest', label: 'sort.likeliest', sort: '-probability' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'title', label: 'sort.recordTitle', sort: 'title' },
  ]);
  const ofStage = stage.value ? { stage_id: stage.value } : {};
  return (
    <DataList
      query={opportunities.useList(search.term, true, { ...filters, ...ofStage, ...order })}
      search={search}
      searchLabel={t('crm.opportunities.search')}
      sort={sort}
      header={<FilterBar label={t('crm.opportunities.fields.stage')} options={stages} {...stage} />}
      filtered={search.filtered || stage.value !== null}
      onClearFilters={() => {
        search.clear();
        stage.onChange(null);
      }}
      keyExtractor={(opportunity) => opportunity.id}
      renderItem={(opportunity) => <OpportunityRow item={describe(opportunity)} />}
      empty={{ title: t('crm.opportunities.empty'), icon: 'bullseye-arrow' }}
      twoLine
    />
  );
}
