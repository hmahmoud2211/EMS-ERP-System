import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import type { BoardColumn } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { opportunitiesApi, type OpportunityListItem } from '../api/crmApi';
import { OUTCOME_LOOKS } from '../utils/looks';
import { PIPELINE_KEYS, UPDATE, usePipelineQuery } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { useStageChoices } from './useStageChoices';

interface Move {
  id: string;
  version: number;
  stage_id: string;
}

/** The board's columns, and moving a card from one to another. */
export function usePipelineBoard(filters: ListFilters) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useCrmText();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId;
  const query = usePipelineQuery(true, filters);
  const changes = can(UPDATE);
  const stages = useStageChoices(changes);
  const [moving, setMoving] = useState<OpportunityListItem | null>(null);
  const move = useRecordAction(
    ({ id, ...body }: Move, headers) => opportunitiesApi.move(id, body, headers),
    PIPELINE_KEYS,
  );
  const choose = (stageId: string) => {
    const stage = stages.find(({ value }) => value === stageId);
    if (!moving || !stage) return;
    const { id, version } = moving;
    setMoving(null);
    if (stage.outcome === 'lost') {
      // It takes a reason, which has a form of its own.
      router.push({ pathname: ROUTES.moveOpportunity, params: { opportunityId: id, stageId } });
      return;
    }
    void move.run({
      send: { id, version, stage_id: stageId },
      done: t('crm.opportunities.done.move', { stage: stage.label }),
    });
  };
  return {
    query,
    columns: (query.data?.stages ?? []).map(({ stage, count, values }) => ({
      stage,
      holds: count,
      heading: {
        key: stage.id,
        title: text.named(stage) ?? '',
        count: format.number(count),
        detail: text.sums(values) || undefined,
        tone: OUTCOME_LOOKS[stage.outcome].tone,
      } satisfies Omit<BoardColumn, 'body'>,
    })),
    /** Null for a card that the user may not move, which the API would refuse. */
    moveOf: (card: OpportunityListItem) =>
      changes && (scopeOf(UPDATE) !== 'own' || card.owner?.id === userId)
        ? () => setMoving(card)
        : null,
    sheet: {
      visible: moving !== null,
      onClose: () => setMoving(null),
      title: t('crm.opportunities.actions.move'),
      message: moving?.title,
      choices: stages
        .filter(({ value }) => value !== moving?.stage.id)
        .map(({ value, label, icon }) => ({ key: value, title: label, icon })),
      onChoose: choose,
    },
  };
}
