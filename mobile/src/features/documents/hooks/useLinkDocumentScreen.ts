import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { Schema } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { documentLinksApi } from '../api/documentsApi';
import { createLinkSchema, type LinkValues } from '../schemas/documentSchemas';
import { documentLinks, useDocumentSource } from './useDocumentQueries';

const FIELDS = ['document_id'] as const;

/** Adds a document of the library to a record, such as a customer (D-125), or a new one. */
export function useLinkDocumentScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { recordType = '', recordId = '' } = useLocalSearchParams<{
    recordType: string;
    recordId: string;
  }>();
  const mutation = useStepUpMutation(
    (body: Schema<'DocumentLinkCreate'>, headers) => documentLinksApi.create(body, headers),
    [documentLinks.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<LinkValues>({
    schema: createLinkSchema,
    defaultValues: { document_id: null },
    apiFields: FIELDS,
  });
  const save = submitWith(async ({ document_id: documentId }) => {
    if (documentId === null) return;
    const body = { document_id: documentId, record_type: recordType, record_id: recordId };
    await mutation.mutateAsync(body);
    toast(t('documents.records.added'));
    goBack();
  }, isStepUpCancelled);
  const params = { recordType, recordId };
  return {
    screen: {
      title: t('documents.records.add'),
      allowed: can('documents.view'),
      loading: null,
      onSave: () => void save(),
      saveLabel: t('actions.add'),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    source: useDocumentSource(),
    // The new one takes this screen's place: once it is saved, the record is next.
    upload: can('documents.create')
      ? () => router.replace({ pathname: ROUTES.uploadDocument, params })
      : null,
  };
}
