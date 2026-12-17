import { useTranslation } from 'react-i18next';

import {
  ActionBar,
  AppButton,
  AppText,
  DynamicForm,
  FormErrorMessage,
  ScreenContainer,
  UnsavedEntries,
} from '@/components';

import { useRequestForm } from '../hooks/useRequestForm';
import type { RequestDraft } from '../hooks/useRequestFormScreen';

export interface RequestFormProps {
  /** The request type's name. */
  title: string;
  /** What the type is for, if its administrator said. */
  intro: string | null;
  draft: RequestDraft;
}

/** The fields of a request, with Save draft and Submit (Rule §14). */
export function RequestForm({ title, intro, draft }: RequestFormProps) {
  const { t } = useTranslation();
  const form = useRequestForm(draft);
  return (
    <ScreenContainer
      scroll
      title={title}
      footer={
        <ActionBar>
          <AppButton
            label={t('approvals.actions.saveDraft')}
            onPress={form.save}
            variant="secondary"
            disabled={form.busy}
          />
          <AppButton
            label={t('approvals.actions.submit')}
            onPress={form.submit}
            loading={form.busy}
          />
        </ActionBar>
      }
    >
      {form.unsaved && <UnsavedEntries />}
      {intro ? <AppText tone="secondary">{intro}</AppText> : null}
      <DynamicForm
        definition={draft.definition}
        control={form.control}
        sources={form.sources}
        valueLabels={form.valueLabels}
      />
      {form.formError ? <FormErrorMessage message={form.formError} /> : null}
    </ScreenContainer>
  );
}
