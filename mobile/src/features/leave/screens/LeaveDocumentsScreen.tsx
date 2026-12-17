import { useTranslation } from 'react-i18next';

import { FormFileUpload, FormScreen } from '@/components';

import { useLeaveDocumentsScreen } from '../hooks/useLeaveDocumentsScreen';

/** Adding documents to a leave that was already sent. */
export function LeaveDocumentsScreen() {
  const { t } = useTranslation();
  const { screen, control, maxFiles } = useLeaveDocumentsScreen();
  return (
    <FormScreen {...screen}>
      <FormFileUpload
        control={control}
        name="documents"
        label={t('leave.documents.title')}
        purpose="leave.document"
        helper={t('leave.documents.addHelper')}
        maxFiles={maxFiles}
        required
      />
    </FormScreen>
  );
}
