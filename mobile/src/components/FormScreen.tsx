import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen } from './AccessDeniedScreen';
import { ActionBar } from './ActionBar';
import { type ActionItem, ActionList } from './ActionList';
import { AppButton } from './AppButton';
import { FormProblem } from './FormProblem';
import { ScreenContainer } from './ScreenContainer';
import { QueryState, type QueryStateProps } from './states/QueryState';
import { UnsavedEntries } from './UnsavedEntries';

export interface FormScreenProps {
  /** Translated, such as "New branch" or "Edit branch". */
  title: string;
  /** The user's grant for this form; without it the screen says so and sends nothing. */
  allowed: boolean;
  /** An edited record still loading, or failed; the fields wait for it. */
  loading?: QueryStateProps['query'] | null;
  onSave: () => void;
  /** Translated: what Save does here, such as "Reverse", when it does more than save. */
  saveLabel?: string;
  /** Shows the fields without Save, for a user who may read but not change them. */
  readOnly?: boolean;
  saving: boolean;
  /** Something was entered and isn't sent yet (`useApiForm`): leaving the screen asks first. */
  unsaved: boolean;
  /** The API's error that names no field (API_CONVENTIONS §7). */
  formError?: string | null;
  /** What else may be done to the record, such as Deactivate, under the fields. */
  actions?: readonly ActionItem[];
  /** The form's fields. */
  children: ReactNode;
}

/**
 * A screen that creates or edits one record (Rule §14): access denied, the record loading, then
 * the fields with Save in the footer and the record's other actions below them.
 */
export function FormScreen({
  title,
  allowed,
  loading,
  onSave,
  saveLabel,
  readOnly = false,
  saving,
  unsaved,
  formError,
  actions = [],
  children,
}: FormScreenProps) {
  const { t } = useTranslation();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (loading) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={loading} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      scroll
      title={title}
      footer={
        readOnly ? undefined : (
          <ActionBar>
            <AppButton label={saveLabel ?? t('actions.save')} onPress={onSave} loading={saving} />
          </ActionBar>
        )
      }
    >
      {unsaved && <UnsavedEntries />}
      {children}
      <FormProblem message={formError} />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
