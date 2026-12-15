import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { orNull } from '@/validation/fields';

import { type WorkflowRead, workflowsApi } from '../api/workflowsApi';
import { createWorkflowSchema, type WorkflowValues } from '../schemas/workflowSchemas';
import { useApprovalCatalogQuery, workflows } from './useWorkflowQueries';

const MANAGE = 'approvals.workflows.manage';
const EMPTY: WorkflowValues = {
  code: '',
  name_en: '',
  name_ar: '',
  entity_type: '',
  cancellable_in_review: false,
  active: true,
};

const toValues = (workflow: WorkflowRead): WorkflowValues => ({
  code: workflow.code,
  name_en: workflow.name_en ?? '',
  name_ar: workflow.name_ar ?? '',
  entity_type: workflow.entity_type,
  cancellable_in_review: workflow.cancellable_in_review,
  active: workflow.active,
});

const toBody = (values: WorkflowValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});
type Body = ReturnType<typeof toBody>;

// A workflow keeps its code and the kind of record it routes, and starts active.
const send = {
  create: ({ active: _active, ...body }: Body, headers?: Record<string, string>) =>
    workflowsApi.create(body, headers),
  update: (id: string, { code: _code, entity_type: _type, ...body }: Body & { version: number }) =>
    workflowsApi.update(id, body),
};

/** A new workflow, which then opens to get its steps, or one's names and rules. */
export function useWorkflowFormScreen() {
  const kind = useRecordKindTitle();
  const form = useRecordForm({
    param: 'workflowId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: workflows.useOne,
    send,
    refresh: [workflows.keys.all],
    schema: createWorkflowSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof WorkflowValues)[],
    titles: {
      create: 'workflows.new',
      update: 'workflows.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: (saved, created) => {
      if (created) {
        router.replace({ pathname: ROUTES.workflow, params: { workflowId: saved.id } });
      } else if (router.canGoBack()) router.back();
    },
  });
  const catalog = useApprovalCatalogQuery(form.screen.allowed);
  return {
    screen: { ...form.screen, loading: form.screen.loading ?? (catalog.data ? null : catalog) },
    control: form.form.control,
    editing: form.editing,
    kinds: (catalog.data?.entity_types ?? []).map(({ entity_type }) => ({
      value: entity_type,
      label: kind(entity_type),
    })),
  };
}
