import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormRecordPicker,
  FormScreen,
  FormSelect,
  FormSwitch,
  FormTextField,
} from '@/components';

import { useServiceFormScreen } from '../hooks/useServiceFormScreen';

/** One service: the requests it is, who does it, and how soon. */
export function ServiceFormScreen() {
  const { t } = useTranslation();
  const form = useServiceFormScreen();
  const { screen, control, editing } = form;
  return (
    <FormScreen {...screen}>
      {editing ? (
        <DetailRow label={t('employeeServices.fields.requestType')} value={form.service} />
      ) : (
        <FormRecordPicker
          control={control}
          name="request_type_id"
          label={t('employeeServices.fields.requestType')}
          helper={t('employeeServices.catalogue.requestTypeHelper')}
          source={form.requestTypes}
          required
        />
      )}
      <FormSelect
        control={control}
        name="category"
        label={t('employeeServices.fields.category')}
        options={form.categories}
        required
      />
      <FormRecordPicker
        control={control}
        name="department_id"
        label={t('employeeServices.fields.department')}
        helper={t('employeeServices.catalogue.departmentHelper')}
        source={form.departments}
        valueLabel={form.departmentLabel}
        required
      />
      <FormTextField
        control={control}
        name="target_days"
        label={t('employeeServices.fields.targetDays')}
        helper={t('employeeServices.catalogue.targetDaysHelper')}
        keyboardType="number-pad"
        ltr
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('employeeServices.catalogue.active')}
          description={t('employeeServices.catalogue.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
