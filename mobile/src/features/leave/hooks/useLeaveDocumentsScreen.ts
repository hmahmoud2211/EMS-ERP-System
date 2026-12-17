import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { uploadedIds } from '@/utils/uploads';
import { withRenamedFields } from '@/validation/renameApiFields';
import { MAX_FILES } from '@/validation/uploads';
import { useApiForm } from '@/validation/useApiForm';

import { leaveRequestsApi } from '../api/leaveApi';
import { createDocumentsSchema, type DocumentsValues, leaveField } from '../schemas/leaveSchemas';
import { leaveRequests } from './useLeaveQueries';

interface Addition {
  id: string;
  version: number;
  file_ids: string[];
}

/** Documents that came after the leave was sent, such as a medical certificate. The ones it has
 * stay. */
export function useLeaveDocumentsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { moduleOn } = usePermissions();
  const { leaveRequestId = '' } = useLocalSearchParams<{ leaveRequestId: string }>();
  const allowed = moduleOn('leave');
  const query = leaveRequests.useOne(leaveRequestId, allowed);
  const request = query.data;
  const add = useStepUpMutation(
    ({ id, ...body }: Addition, headers) =>
      withRenamedFields(leaveRequestsApi.act(id, 'add-documents', body, headers), leaveField),
    [leaveRequests.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<DocumentsValues>({
    schema: createDocumentsSchema,
    defaultValues: { documents: [] },
    apiFields: ['documents'],
  });
  const save = submitWith(async ({ documents }) => {
    if (!request) return;
    const { id, version } = request;
    await add.mutateAsync({ id, version, file_ids: uploadedIds(documents) });
    toast(t('leave.documents.added'));
    goBack();
  }, isStepUpCancelled);
  return {
    control: form.control,
    /** Room for as many as one leave can have, beside those it has. */
    maxFiles: MAX_FILES - (request?.confidential?.files.length ?? 0),
    screen: {
      title: t('leave.documents.add'),
      allowed,
      loading: request ? null : query,
      onSave: () => void save(),
      saving: add.isPending,
      unsaved,
      formError,
    },
  };
}
