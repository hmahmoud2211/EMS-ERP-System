import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';
import { orNull } from '@/validation/fields';

import { categoriesApi, type CategoryRead } from '../api/documentsApi';
import { type CategoryValues, createCategorySchema } from '../schemas/documentSchemas';
import { categories, retentionPolicies, useRetentionPolicySource } from './useDocumentQueries';

const MANAGE = 'documents.retention.manage';

/** The kinds of documents (`documents.retention.manage` to change them). */
export function useCategoriesScreen() {
  const name = useLocalizedName();
  return useRecordList<CategoryRead>({
    view: 'documents.view',
    useList: categories.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: !item.active,
    }),
    open: { permission: MANAGE, route: ROUTES.documentCategory, param: 'categoryId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newDocumentCategory,
      label: 'documents.categories.new',
    },
  });
}

const EMPTY: CategoryValues = {
  code: '',
  name_en: '',
  name_ar: '',
  active: true,
  retention_policy_id: null,
};

const toValues = (category: CategoryRead): CategoryValues => ({
  code: category.code,
  name_en: category.name_en ?? '',
  name_ar: category.name_ar ?? '',
  active: category.active,
  retention_policy_id: category.retention_policy_id,
});

const toBody = (values: CategoryValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});
type Body = ReturnType<typeof toBody>;

// A category keeps its code, and starts active.
const send = {
  create: ({ active: _active, ...body }: Body, headers?: Record<string, string>) =>
    categoriesApi.create(body, headers),
  update: (id: string, { code: _code, ...body }: Body & { version: number }) =>
    categoriesApi.update(id, body),
};

/** A new kind of document, or one's names and the retention policy its documents start with. */
export function useCategoryFormScreen() {
  const name = useLocalizedName();
  const form = useRecordForm({
    param: 'categoryId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: categories.useOne,
    send,
    refresh: [categories.keys.all],
    schema: createCategorySchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof CategoryValues)[],
    titles: {
      create: 'documents.categories.new',
      update: 'documents.categories.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const policy = retentionPolicies.useOne(form.record?.retention_policy_id).data;
  return {
    screen: form.screen,
    control: form.form.control,
    editing: form.editing,
    policies: useRetentionPolicySource(),
    policyLabel: policy ? name(policy.name_en, policy.name_ar) : null,
  };
}
