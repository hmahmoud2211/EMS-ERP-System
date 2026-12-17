import { useTranslation } from 'react-i18next';

import { FormFileUpload, FormScreen, FormTextField, NoticeCard } from '@/components';
import { RequestTypeField } from '@/features/approvals';

import { PreviewCard } from '../components/PreviewCard';
import { SpanFields } from '../components/SpanFields';
import { useLeaveFormScreen } from '../hooks/useLeaveFormScreen';
import { MAX_DOCUMENTS } from '../schemas/leaveSchemas';

/** Asking for leave: which, when, what it would come to, and what it is for. */
export function LeaveFormScreen() {
  const { t } = useTranslation();
  const form = useLeaveFormScreen();
  const { control } = form;
  return (
    <FormScreen {...form.screen}>
      {form.nothingToAsk && (
        <NoticeCard title={t('leave.balances.empty')} message={t('leave.requests.askHr')} />
      )}
      <SpanFields control={control} span={form.span} />
      {form.preview && <PreviewCard preview={form.preview} />}
      <FormTextField
        control={control}
        name="reason"
        label={t('leave.fields.reason')}
        helper={t('leave.fields.reasonHelper')}
        multiline
      />
      <FormFileUpload
        control={control}
        name="documents"
        label={t('leave.documents.title')}
        purpose="leave.document"
        helper={form.documentsHelper}
        maxFiles={MAX_DOCUMENTS}
      />
      <RequestTypeField control={control} types={form.types} />
    </FormScreen>
  );
}
