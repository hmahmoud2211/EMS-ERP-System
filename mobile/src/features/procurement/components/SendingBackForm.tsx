import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormDateField,
  FormErrorMessage,
  FormRecordPicker,
  FormScreen,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';
import { joinDetails } from '@/localization';

import type { GoodsReceiptRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';
import { useSendingBackForm } from '../hooks/useSendingBackForm';
import type { SendingBackKind } from '../schemas/sendingBackSchema';
import { SendingBackLineFields } from './SendingBackLineFields';

export interface SendingBackFormProps {
  receipt: GoodsReceiptRead;
  kind: SendingBackKind;
}

/** An inspection of what came, or a return of it to its supplier. */
export function SendingBackForm({ receipt, kind }: SendingBackFormProps) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const form = useSendingBackForm(receipt, kind);
  const { control, lines, problem } = form;
  return (
    <FormScreen
      {...form.screen}
      title={t(`procurement.sendingBack.title.${kind}`)}
      saveLabel={t(`procurement.sendingBack.save.${kind}`)}
      allowed
    >
      <FormSection title={joinDetails([receipt.number, text.named(receipt.supplier)])}>
        <AppText tone="secondary">{t(`procurement.sendingBack.intro.${kind}`)}</AppText>
        <FormDateField
          control={control}
          name="day"
          label={t(`procurement.sendingBack.day.${kind}`)}
          minimumDate={form.earliest}
          maximumDate={form.today}
          required
        />
        {kind === 'return' && (
          <FormSelect
            control={control}
            name="reason"
            label={t('procurement.returns.fields.reason')}
            options={form.reasons}
            required
          />
        )}
        {receipt.warehouse && (
          <FormRecordPicker
            control={control}
            name="warehouse_id"
            label={t('procurement.sendingBack.warehouse')}
            source={form.warehouses}
            valueLabel={form.warehouseLabel}
            onChosen={form.onWarehouse}
            required
          />
        )}
      </FormSection>
      <FormSection title={t('procurement.receipts.lines')}>
        {problem && <FormErrorMessage message={problem} />}
        {lines.map((line, index) => (
          <SendingBackLineFields key={line.item.receipt_line_id} form={form} index={index} />
        ))}
      </FormSection>
      <FormSection>
        <FormTextField
          control={control}
          name="note"
          label={t('procurement.receipts.fields.note')}
          multiline
        />
      </FormSection>
    </FormScreen>
  );
}
