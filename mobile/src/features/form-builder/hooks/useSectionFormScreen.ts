import { router } from 'expo-router';
import type { TFunction } from 'i18next';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { optionalText, orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { moveSection } from '../utils/sections';
import { useFieldActions } from './useFieldActions';
import { useFormDraft } from './useFormDraft';

const schema = (t: TFunction) =>
  z.object({ title_en: optionalText(t, 200), title_ar: optionalText(t, 200) });

/** A section's titles, its place, and its removal with every field in it. */
export function useSectionFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const draft = useFormDraft();
  const { sections, params } = draft;
  const { sectionKey = '' } = params;
  const section = sections.find((each) => each.key === sectionKey);
  const replace = useStepUpMutation(draft.replace, draft.refresh);
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema,
    defaultValues: { title_en: '', title_ar: '' },
    values: useMemo(
      () => section && { title_en: section.title_en ?? '', title_ar: section.title_ar ?? '' },
      [section],
    ),
    apiFields: ['title_en', 'title_ar'],
  });
  const submit = submitWith(async ({ title_en, title_ar }) => {
    const titles = { title_en: orNull(title_en), title_ar: orNull(title_ar) };
    await replace.mutateAsync(
      sections.map((each) => (each.key === sectionKey ? { ...each, ...titles } : each)),
    );
    toast(t('records.done.saved'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  const actions = useFieldActions(
    draft,
    section && {
      earlier: moveSection(sections, sectionKey, 'earlier'),
      later: moveSection(sections, sectionKey, 'later'),
      removed: sections.filter((each) => each.key !== sectionKey),
      confirm: {
        title: t('formBuilder.removeSectionTitle'),
        message: t('formBuilder.removeSectionMessage', { count: section.fields.length }),
        label: t('formBuilder.removeSection'),
      },
    },
  );
  return {
    control: form.control,
    screen: {
      title: t('formBuilder.editSection'),
      allowed: draft.allowed,
      loading: draft.query.data ? null : draft.query,
      onSave: () => void submit(),
      saving: replace.isPending,
      unsaved,
      formError,
      actions,
    },
  };
}
