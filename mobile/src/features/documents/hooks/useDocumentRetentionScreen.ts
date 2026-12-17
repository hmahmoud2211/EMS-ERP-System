import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { documentsApi } from '../api/documentsApi';
import { documents, useRetentionPolicySource } from './useDocumentQueries';

const schema = () => z.object({ retention_policy_id: z.string().nullable() });

/** What a document is kept under (`documents.retention.manage`), or nothing. */
export function useDocumentRetentionScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { documentId = '' } = useLocalSearchParams<{ documentId: string }>();
  const allowed = can('documents.retention.manage');
  const record = documents.useOne(documentId, allowed);
  const document = record.data;
  const choose = useStepUpMutation(
    (body: { version: number; retention_policy_id: string | null }, headers) =>
      documentsApi.act(documentId, 'set-retention-policy', body, headers),
    [documents.keys.all],
  );
  const policy = document?.retention_policy;
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema,
    defaultValues: { retention_policy_id: null },
    values: useMemo(
      () => (document ? { retention_policy_id: policy?.id ?? null } : undefined),
      [document, policy],
    ),
    apiFields: ['retention_policy_id'],
  });
  const save = submitWith(async (values) => {
    if (!document) return;
    await choose.mutateAsync({ version: document.version, ...values });
    toast(t('records.done.saved'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  return {
    control: form.control,
    policies: useRetentionPolicySource(),
    policyLabel: policy ? name(policy.name_en, policy.name_ar) : null,
    screen: {
      title: t('documents.actions.retention'),
      allowed,
      loading: document ? null : record,
      onSave: () => void save(),
      saving: form.formState.isSubmitting,
      unsaved,
      formError,
    },
  };
}
