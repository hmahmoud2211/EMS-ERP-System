import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';
import { changedPart } from '@/utils/changedPart';

import { type MilestoneCreate, milestonesApi } from '../api/planApi';
import { OVER } from '../constants/projectLooks';
import { createMilestoneSchema, type MilestoneValues } from '../schemas/planSchemas';
import { EMPTY_MILESTONE, toMilestoneBody, toMilestoneValues } from '../utils/planValues';
import { PLAN, useMilestoneQuery, useMilestonesQuery } from './usePlanQueries';
import { AFTER_PROJECT_CHANGE, projects } from './useProjectQueries';

type Reaching = 'reach' | 'reopen';

/** A milestone of a project (D-136), and that it was reached today. It may stand for a payment of
 * the contract; reaching it bills nothing yet. */
export function usePlanMilestoneFormScreen() {
  const { t } = useTranslation();
  const { projectId = '' } = useLocalSearchParams<{ projectId: string }>();
  const project = projects.useOne(projectId).data;
  const plan = useMilestonesQuery(projectId).data;
  const milestones = plan?.items ?? [];
  const { form, record, screen } = useRecordForm({
    param: 'milestoneId',
    permissions: { create: PLAN, update: PLAN },
    useRecord: (id, enabled) => useMilestoneQuery(projectId, id, enabled),
    send: {
      create: async (body: MilestoneCreate) =>
        changedPart((await milestonesApi.add(projectId, body)).items, milestones),
      update: async (id: string, body: MilestoneCreate & { version: number }) =>
        changedPart((await milestonesApi.change(projectId, id, body)).items, [], id),
    },
    refresh: AFTER_PROJECT_CHANGE,
    schema: createMilestoneSchema,
    empty: EMPTY_MILESTONE,
    toValues: toMilestoneValues,
    toBody: toMilestoneBody,
    apiFields: Object.keys(EMPTY_MILESTONE) as (keyof MilestoneValues)[],
    titles: {
      create: 'projects.milestones.new',
      update: 'projects.milestones.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const over = project !== undefined && OVER.includes(project.status);
  const reached = record?.reached_on != null;
  const { run } = useRecordAction(
    ({ id, action, version }: { id: string; action: Reaching; version: number }) =>
      milestonesApi.act(projectId, id, action, { version }),
    AFTER_PROJECT_CHANGE,
  );
  const removing = useDeleteAction({
    send: (id) => milestonesApi.remove(projectId, id),
    refresh: AFTER_PROJECT_CHANGE,
    record: reached ? null : record,
    name: record?.name ?? '',
    message: t('projects.milestones.deleteMessage'),
    onDeleted: () => goBack(),
  });
  const actions: ActionItem[] = [];
  if (record) {
    const { id, version } = record;
    const action: Reaching = reached ? 'reopen' : 'reach';
    const label = t(`projects.milestones.${action}`);
    actions.push({
      key: action,
      label,
      icon: reached ? 'undo-variant' : 'flag-checkered',
      onPress: () =>
        void run({
          send: { id, action, version },
          confirm: {
            title: t(`projects.milestones.${action}Title`),
            message: t(`projects.milestones.${action}Message`),
            confirmLabel: label,
          },
          done: t(`projects.milestones.${action}Done`),
        }).then((worked) => worked && goBack()),
    });
  }
  const taken = new Set(
    milestones.filter(({ id }) => id !== record?.id).map((each) => each.contract_milestone_id),
  );
  const payments = (plan?.contract_payments ?? []).filter(({ id }) => !taken.has(id));
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && project?.can_plan !== false,
      readOnly: over || reached,
      actions: over ? [] : [...actions, ...removing],
    },
    control: form.control,
    /** Null where the contract bills nothing that is still free. */
    payments:
      payments.length > 0
        ? [
            { value: '', label: t('projects.milestones.noPayment') },
            ...payments.map(({ id, title }) => ({ value: id, label: title })),
          ]
        : null,
  };
}
