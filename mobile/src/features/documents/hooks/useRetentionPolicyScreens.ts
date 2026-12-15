import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { orNull, toWholeNumber } from '@/validation/fields';

import { retentionPoliciesApi, type RetentionPolicyRead } from '../api/documentsApi';
import {
  createRetentionPolicySchema,
  type RetentionPolicyValues,
} from '../schemas/documentSchemas';
import { retentionPolicies } from './useDocumentQueries';

const MANAGE = 'documents.retention.manage';
export const RETENTION_ACTIONS = ['review', 'archive', 'delete'] as const;

/** How long documents are kept, and what happens then. */
export function useRetentionPoliciesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  return useRecordList<RetentionPolicyRead>({
    view: 'documents.view',
    useList: retentionPolicies.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([
        item.code,
        t('documents.retention.days', {
          count: item.retain_days,
          days: format.number(item.retain_days),
        }),
        t(`documents.retention.actions.${item.action}`),
      ]),
      inactive: !item.active,
    }),
    open: { permission: MANAGE, route: ROUTES.retentionPolicy, param: 'retentionPolicyId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newRetentionPolicy,
      label: 'documents.retention.new',
    },
  });
}

const EMPTY: RetentionPolicyValues = {
  code: '',
  name_en: '',
  name_ar: '',
  active: true,
  retain_days: '',
  action: 'review',
};

const toValues = (policy: RetentionPolicyRead): RetentionPolicyValues => ({
  code: policy.code,
  name_en: policy.name_en ?? '',
  name_ar: policy.name_ar ?? '',
  active: policy.active,
  retain_days: String(policy.retain_days),
  action: policy.action,
});

const toBody = (values: RetentionPolicyValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  retain_days: toWholeNumber(values.retain_days) ?? 0,
});
type Body = ReturnType<typeof toBody>;

// A policy keeps its code, and starts active.
const send = {
  create: ({ active: _active, ...body }: Body, headers?: Record<string, string>) =>
    retentionPoliciesApi.create(body, headers),
  update: (id: string, { code: _code, ...body }: Body & { version: number }) =>
    retentionPoliciesApi.update(id, body),
};

/** A new retention policy, or one's period and what happens at its end. */
export function useRetentionPolicyFormScreen() {
  const { t } = useTranslation();
  const form = useRecordForm({
    param: 'retentionPolicyId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: retentionPolicies.useOne,
    send,
    refresh: [retentionPolicies.keys.all],
    schema: createRetentionPolicySchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof RetentionPolicyValues)[],
    titles: {
      create: 'documents.retention.new',
      update: 'documents.retention.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  return {
    screen: form.screen,
    control: form.form.control,
    editing: form.editing,
    actions: RETENTION_ACTIONS.map((value) => ({
      value,
      label: t(`documents.retention.actions.${value}`),
    })),
  };
}
