import { useTranslation } from 'react-i18next';
import { useWatch } from 'react-hook-form';

import type { ActionItem } from '@/components';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';

import { type StageRead, stagesApi } from '../api/setUpApi';
import { createStageSchema, type StageValues } from '../schemas/pipelineSchemas';
import { OUTCOMES } from '../utils/looks';
import { EMPTY_STAGE, toStageBody, toStageValues } from '../utils/pipelineValues';
import { opportunities, SET_UP } from './useCrmQueries';
import { stageKeys, useStageQuery, useStagesQuery } from './useSetUpQueries';

const FIELDS = Object.keys(EMPTY_STAGE) as (keyof StageValues)[];
// A stage's name shows on every opportunity in it.
const REFRESH = [stageKeys.all, opportunities.keys.all];

const toBody = (values: StageValues) => ({
  fields: toStageBody(values),
  outcome: values.outcome,
  active: values.active,
});
type StageBody = ReturnType<typeof toBody>;

// What a stage means never changes, and a new one is in use.
const send = {
  create: ({ fields, outcome }: StageBody, headers?: ActionHeaders) =>
    stagesApi.create({ ...fields, outcome }, headers),
  update: (id: string, { fields, active, version }: StageBody & { version: number }) =>
    stagesApi.update(id, { ...fields, active, version }),
};

/** A new stage, or one's names, how likely it makes a sale, and its place among the others. */
export function useStageFormScreen() {
  const { t } = useTranslation();
  const { form, record, editing, screen } = useRecordForm({
    param: 'stageId',
    permissions: { create: SET_UP, update: SET_UP },
    useRecord: useStageQuery,
    send,
    refresh: REFRESH,
    schema: createStageSchema,
    empty: EMPTY_STAGE,
    toValues: toStageValues,
    toBody,
    apiFields: FIELDS,
    titles: {
      create: 'crm.stages.new',
      update: 'crm.stages.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const stages = useStagesQuery(screen.allowed).data ?? [];
  const place = useRecordAction(
    (stageIds: string[], headers) => stagesApi.reorder(stageIds, headers),
    REFRESH,
  );
  return {
    screen: { ...screen, actions: record ? moves(record, stages) : [] },
    control: form.control,
    editing,
    open: useWatch({ control: form.control, name: 'outcome' }) === 'open',
    outcome: record ? t(`crm.stages.outcomes.${record.outcome}`) : null,
    outcomes: OUTCOMES.map((value) => ({
      value,
      label: t(`crm.stages.outcomes.${value}`),
      description: t(`crm.stages.meanings.${value}`),
    })),
  };

  /** Changing places with the one before it, or after it, of those that lead as far. */
  function moves({ id, outcome }: StageRead, all: readonly StageRead[]): ActionItem[] {
    const order = all.map((stage) => stage.id);
    const at = order.indexOf(id);
    return (['earlier', 'later'] as const).flatMap((where) => {
      const other = all[where === 'earlier' ? at - 1 : at + 1];
      if (at < 0 || other?.outcome !== outcome) return [];
      const swapped = order.map((each) => (each === id ? other.id : each === other.id ? id : each));
      const item: ActionItem = {
        key: where,
        label: t(`crm.stages.${where}`),
        icon: where === 'earlier' ? 'arrow-up' : 'arrow-down',
        onPress: () => void place.run({ send: swapped, done: t('crm.stages.moved') }),
      };
      return [item];
    });
  }
}
