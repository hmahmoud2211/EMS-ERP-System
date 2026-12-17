import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormFileUpload,
  FormRecordPicker,
  FormScreen,
  FormTextField,
  SectionHeader,
} from '@/components';

import { SpanFields } from '../components/SpanFields';
import { useEntryFormScreen } from '../hooks/useEntryFormScreen';
import { MAX_DOCUMENTS } from '../schemas/leaveSchemas';

/** Leave entered by HR for somebody else. */
export function EntryFormScreen() {
  const { t } = useTranslation();
  const { screen, control, span, employee, employees } = useEntryFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('leave.entries.explained')}</AppText>
      {employee ? (
        <SectionHeader title={employee} />
      ) : (
        <FormRecordPicker
          control={control}
          name="employee_id"
          label={t('leave.fields.employee')}
          source={employees}
          required
        />
      )}
      <SpanFields control={control} span={span} />
      <FormTextField
        control={control}
        name="reason"
        label={t('leave.fields.reason')}
        helper={t('leave.entries.reasonHelper')}
        multiline
        required
      />
      <FormFileUpload
        control={control}
        name="documents"
        label={t('leave.documents.title')}
        purpose="leave.document"
        maxFiles={MAX_DOCUMENTS}
      />
    </FormScreen>
  );
}
