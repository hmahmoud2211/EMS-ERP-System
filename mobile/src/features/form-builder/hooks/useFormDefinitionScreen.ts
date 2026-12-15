import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordVersions } from '@/hooks/useRecordVersions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { formVersionsApi } from '../api/formsApi';
import { forms, formVersionKeys, useFormVersionsQuery } from './useFormQueries';

/** A request form with its versions. */
export function useFormDefinitionScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { formId = '' } = useLocalSearchParams<{ formId: string }>();
  const allowed = can('approvals.workflows.view');
  const manages = can('approvals.forms.manage');
  const query = forms.useOne(formId, allowed);
  const versions = useRecordVersions({
    query: useFormVersionsQuery(formId, allowed),
    manages,
    createDraft: (headers) => formVersionsApi.createDraft(formId, headers),
    refresh: [formVersionKeys.all],
    open: (versionId) =>
      router.push({ pathname: ROUTES.formVersion, params: { formId, versionId } }),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('formBuilder.edit'),
    icon: 'tune-variant',
    onPress: () => router.push({ pathname: ROUTES.editForm, params: { formId } }),
  };
  const form = query.data;
  return {
    allowed,
    query,
    title: form ? name(form.name_en, form.name_ar) : t('formBuilder.one'),
    form: form && { code: form.code, inactive: !form.active },
    versions: versions.rows,
    actions: manages ? [...versions.actions, edit] : [],
  };
}
