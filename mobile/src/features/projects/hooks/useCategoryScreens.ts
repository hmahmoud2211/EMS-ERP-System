import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { categoriesApi, type CategoryCreate, type CategoryRead } from '../api/projectsApi';
import { type CategoryValues, createCategorySchema } from '../schemas/projectSchemas';
import { CATEGORIES, categories, VIEW } from './useProjectQueries';

/** The types of projects; each opens in its form. */
export function useCategoriesScreen() {
  const name = useLocalizedName();
  return useRecordList<CategoryRead>({
    // As the API has it: whoever sees projects reads their types.
    view: VIEW,
    useList: categories.useList,
    describe: (category) => ({
      title: name(category.name_en, category.name_ar),
      subtitle: category.code,
      inactive: category.status === 'inactive',
    }),
    open: { permission: CATEGORIES, route: ROUTES.projectCategory, param: 'categoryId' },
    create: {
      permission: CATEGORIES,
      route: ROUTES.newProjectCategory,
      label: 'projects.categories.new',
    },
  });
}

const EMPTY: CategoryValues = { code: '', name_en: '', name_ar: '' };

const toValues = (category: CategoryRead): CategoryValues => ({
  code: category.code,
  name_en: category.name_en ?? '',
  name_ar: category.name_ar ?? '',
});

const toBody = (values: CategoryValues): CategoryCreate => ({
  code: values.code,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** A new type of project, or one's code, names, and status. */
export function useCategoryFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.projectCategories);
  const { form, record, screen } = useRecordForm({
    param: 'categoryId',
    permissions: { create: CATEGORIES, update: CATEGORIES },
    useRecord: categories.useOne,
    send: { create: categoriesApi.create, update: categoriesApi.update },
    refresh: [categories.keys.all],
    schema: createCategorySchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof CategoryValues)[],
    titles: {
      create: 'projects.categories.new',
      update: 'projects.categories.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: categoriesApi,
    refresh: categories.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(CATEGORIES),
    deletable: true,
    onDeleted: done,
  });
  return { screen: { ...screen, actions }, control: form.control };
}
