import { Fragment } from 'react';
import { useTranslation } from 'react-i18next';

import {
  AppButton,
  FormErrorMessage,
  FormRecordPicker,
  FormScreen,
  FormSection,
  FormTextField,
} from '@/components';

import type { OperationRead } from '../api/stockApi';
import { useReturnForm } from '../hooks/useReturnForm';

/** How much of each thing that was issued comes back, and where it goes. */
export function ReturnForm({ issue }: { issue: OperationRead }) {
  const { t } = useTranslation();
  const form = useReturnForm(issue);
  const { control } = form;
  return (
    <FormScreen
      {...form.screen}
      title={t('inventory.returns.new')}
      saveLabel={t('inventory.returns.save')}
      allowed
    >
      <FormSection title={t('inventory.returns.what')}>
        {form.lines.map(({ key, name, label, helper, all }) => (
          <Fragment key={key}>
            <FormTextField
              control={control}
              name={name}
              label={label}
              helper={helper}
              keyboardType="decimal-pad"
              ltr
            />
            <AppButton
              label={t('inventory.returns.all')}
              accessibilityLabel={t('inventory.returns.allOf', { product: label })}
              onPress={all}
              variant="tertiary"
            />
          </Fragment>
        ))}
        {form.linesError && <FormErrorMessage message={form.linesError} />}
      </FormSection>
      <FormSection title={t('inventory.returns.where')}>
        <FormRecordPicker
          control={control}
          name="warehouse_id"
          label={t('inventory.warehouses.one')}
          source={form.warehouses}
          valueLabel={form.warehouseLabel}
          onChosen={form.onWarehouse}
          required
        />
        <FormRecordPicker
          key={form.warehouseId}
          control={control}
          name="location_id"
          label={t('inventory.bins.one')}
          helper={t('inventory.returns.binHelper')}
          source={form.bins}
          required
        />
        <FormTextField
          control={control}
          name="note"
          label={t('inventory.operations.note')}
          multiline
        />
      </FormSection>
    </FormScreen>
  );
}
