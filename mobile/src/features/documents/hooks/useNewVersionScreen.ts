import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { uploadedIds } from '@/utils/uploads';
import { orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { documentsApi } from '../api/documentsApi';
import { createVersionSchema } from '../schemas/documentSchemas';
import { documents } from './useDocumentQueries';

/** A new version of a document, which becomes its current one; a decided document is a draft
 * again, as the new file needs a decision of its own (D-092). */
export function useNewVersionScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { documentId = '' } = useLocalSearchParams<{ documentId: string }>();
  const allowed = can('documents.update');
  const record = documents.useOne(documentId, allowed);
  const document = record.data;
  const add = useStepUpMutation(
    (body: Parameters<typeof documentsApi.addVersion>[1], headers) =>
      documentsApi.addVersion(documentId, body, headers),
    [documents.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: createVersionSchema,
    defaultValues: { file_id: [], change_note: '' },
    apiFields: ['file_id', 'change_note'],
  });
  const save = submitWith(async (values) => {
    if (!document) return;
    const [file_id = ''] = uploadedIds(values.file_id);
    const change_note = orNull(values.change_note);
    await add.mutateAsync({ version: document.version, file_id, change_note });
    toast(t('documents.done.newVersion'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  const decided = document?.status === 'approved' || document?.status === 'rejected';
  return {
    control: form.control,
    notice: decided ? t('documents.newVersionNotice') : null,
    screen: {
      title: t('documents.actions.newVersion'),
      allowed,
      loading: document ? null : record,
      onSave: () => void save(),
      saving: form.formState.isSubmitting,
      unsaved,
      formError,
    },
  };
}
