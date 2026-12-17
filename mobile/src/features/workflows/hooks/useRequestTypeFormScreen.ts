import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { APP_ICONS, type AppIconName, type SelectOption } from '@/components';
import { forms, useFormSource } from '@/features/form-builder';
import { departments, useDepartmentSource } from '@/features/organizations';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { createRequestTypeSchema, type RequestTypeValues } from '../schemas/workflowSchemas';
import {
  EMPTY_TYPE,
  GENERIC_REQUEST,
  REQUEST_ICONS,
  sendType,
  toTypeBody,
  toTypeValues,
} from '../utils/requestTypeValues';
import {
  requestTypes,
  useApprovalCatalogQuery,
  useWorkflowSource,
  workflows,
} from './useWorkflowQueries';

const MANAGE = 'approvals.request_types.manage';
const schema = createRequestTypeSchema(GENERIC_REQUEST);

/** Any of the app's icons shows as itself, so one set elsewhere isn't lost. */
function iconOption(icon: string): SelectOption {
  const known = (APP_ICONS as readonly string[]).includes(icon);
  return { value: icon, label: icon, icon: known ? (icon as AppIconName) : undefined };
}

/** A new kind of request, or one's names, form, and workflow. */
export function useRequestTypeFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const kind = useRecordKindTitle();
  const form = useRecordForm({
    param: 'requestTypeId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: requestTypes.useOne,
    send: sendType,
    refresh: [requestTypes.keys.all, ['request-catalog']],
    schema,
    empty: EMPTY_TYPE,
    toValues: toTypeValues,
    toBody: toTypeBody,
    apiFields: Object.keys(EMPTY_TYPE) as (keyof RequestTypeValues)[],
    titles: {
      create: 'workflows.requestTypes.new',
      update: 'workflows.requestTypes.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { control } = form.form;
  const { record } = form;
  const entityType = useWatch({ control, name: 'entity_type' });
  const catalog = useApprovalCatalogQuery(form.screen.allowed);
  const requestForm = forms.useOne(record?.form_definition_id).data;
  const workflow = workflows.useOne(record?.workflow_definition_id).data;
  const { can } = usePermissions();
  const seesDepartments = can('organizations.view');
  const department = departments.useOne(record?.department_id, seesDepartments).data;
  const departmentSource = useDepartmentSource();
  const own = record?.icon;
  const icons = REQUEST_ICONS.map((icon) => ({
    value: icon as string,
    label: t(`workflows.icons.${icon}`),
    icon,
  }));
  return {
    screen: form.screen,
    control,
    editing: form.editing,
    generic: entityType === GENERIC_REQUEST,
    kinds: (catalog.data?.entity_types ?? []).map(({ entity_type }) => ({
      value: entity_type,
      label: kind(entity_type),
    })),
    icons: own && !icons.some(({ value }) => value === own) ? [...icons, iconOption(own)] : icons,
    // A workflow routes one kind of record, so another kind needs another one.
    clearWorkflow: () => form.form.setValue('workflow_definition_id', null),
    forms: useFormSource(),
    formLabel: requestForm ? name(requestForm.name_en, requestForm.name_ar) : null,
    workflows: useWorkflowSource(entityType),
    workflowLabel: workflow ? name(workflow.name_en, workflow.name_ar) : null,
    /** Null for whoever can't look up departments: what is set stays. */
    audience: seesDepartments
      ? {
          source: departmentSource,
          valueLabel: department ? name(department.name_en, department.name_ar) : null,
        }
      : null,
  };
}
