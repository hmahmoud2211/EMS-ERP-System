import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useConditionText } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { type FormFieldData, type FormSectionData, formVersionsApi } from '../api/formsApi';
import { fieldsOf } from '../utils/sections';
import { useFieldFacts } from './useFieldFacts';
import { forms, formVersionKeys, useFormVersionQuery } from './useFormQueries';

/** One version's sections and fields; a draft's may be changed, then published for good. */
export function useFormVersionScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ formId: string; versionId: string }>();
  const { formId = '', versionId = '' } = params;
  const allowed = can('approvals.workflows.view');
  const query = useFormVersionQuery(versionId, allowed);
  const form = forms.useOne(formId, allowed).data;
  const version = query.data;
  const facts = useFieldFacts(useMemo(() => fieldsOf(version?.sections ?? []), [version]));
  const conditionText = useConditionText();
  const { run } = useRecordAction(
    ({ id }: { id: string }, headers) => formVersionsApi.publish(id, headers),
    [formVersionKeys.all],
  );
  const editable = can('approvals.forms.manage') && version?.status === 'draft';
  const place = { formId, versionId };

  const field = (each: FormFieldData) => {
    const shown = facts && conditionText(each.visible_when, facts);
    return {
      key: each.key,
      title: name(each.label_en, each.label_ar),
      subtitle: joinDetails([
        t(`formBuilder.types.${each.type}`),
        each.required && t('formBuilder.required'),
      ]),
      meta: shown ? t('formBuilder.shownWhen', { condition: shown }) : undefined,
      onPress: editable
        ? () =>
            router.push({ pathname: ROUTES.formField, params: { ...place, fieldKey: each.key } })
        : undefined,
    };
  };
  const section = (each: FormSectionData, index: number) => ({
    key: each.key,
    title:
      each.title_en || each.title_ar
        ? name(each.title_en, each.title_ar)
        : t('formBuilder.section', { number: format.number(index + 1) }),
    fields: each.fields.map(field),
    edit: editable
      ? () =>
          router.push({ pathname: ROUTES.formSection, params: { ...place, sectionKey: each.key } })
      : undefined,
    addField: editable
      ? () =>
          router.push({ pathname: ROUTES.newFormField, params: { ...place, section: each.key } })
      : undefined,
  });

  const filled = version !== undefined && version.sections.length > 0;
  const actions: ActionItem[] = [];
  if (filled) {
    actions.push({
      key: 'preview',
      label: t('formBuilder.preview'),
      icon: 'cellphone',
      onPress: () => router.push({ pathname: ROUTES.formPreview, params: place }),
    });
  }
  if (filled && editable) {
    actions.push({
      key: 'publish',
      label: t('versions.publish'),
      icon: 'check-all',
      onPress: () =>
        void run({
          send: { id: versionId },
          confirm: {
            title: t('versions.publishTitle'),
            message: t('formBuilder.publishMessage'),
            confirmLabel: t('versions.publish'),
          },
          done: t('versions.publishedNow'),
        }),
    });
  }
  return {
    allowed,
    query,
    title: version
      ? t('versions.number', { number: format.number(version.version_no) })
      : t('formBuilder.one'),
    version: version && {
      form: form ? name(form.name_en, form.name_ar) : null,
      status: version.status,
      sections: version.sections.map(section),
    },
    addSection: editable
      ? () => router.push({ pathname: ROUTES.newFormField, params: place })
      : undefined,
    actions,
  };
}

export type FormSectionView = NonNullable<
  ReturnType<typeof useFormVersionScreen>['version']
>['sections'][number];
