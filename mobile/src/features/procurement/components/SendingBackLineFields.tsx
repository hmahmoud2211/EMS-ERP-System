import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  AppText,
  FormMultiSelect,
  FormRecordPicker,
  FormTextField,
} from '@/components';
import { isZeroDecimal } from '@/utils/decimals';

import { useProcurementText } from '../hooks/useProcurementText';
import type { SendingBackFormState } from '../hooks/useSendingBackForm';
import { goesBack } from '../schemas/sendingBackSchema';

export interface SendingBackLineFieldsProps {
  form: SendingBackFormState;
  index: number;
}

/** What is said of one thing that came: how much is good, how much goes back, and from where. */
export function SendingBackLineFields({ form, index }: SendingBackLineFieldsProps) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { control, setValue, kind, warehouseId } = form;
  const line = form.lines[index];
  if (!line) return null;
  const { item } = line;
  const at = `lines.${index}` as const;
  const inspecting = kind === 'inspection';
  const what = item.name;
  const all = inspecting ? 'accepted' : 'quantity';
  const label = t(`procurement.sendingBack.${inspecting ? 'rejected' : 'back'}`);
  const serial = item.serials.length > 0;
  return (
    <AppCard title={what}>
      <AppText tone="secondary">
        {t(`procurement.sendingBack.left.${kind}`, {
          quantity: text.quantity(item.remaining, item.unit),
        })}
      </AppText>
      {inspecting && (
        <FormTextField
          control={control}
          name={`${at}.accepted`}
          label={t('procurement.sendingBack.accepted')}
          accessibilityLabel={t('procurement.sendingBack.acceptedOf', { what })}
          keyboardType="decimal-pad"
          ltr
        />
      )}
      {(inspecting || !serial) && (
        <AppButton
          label={t(`procurement.sendingBack.all.${kind}`)}
          accessibilityLabel={t(`procurement.sendingBack.allOf.${kind}`, { what })}
          onPress={() =>
            setValue(`${at}.${all}`, item.remaining, { shouldDirty: true, shouldValidate: true })
          }
          variant="tertiary"
        />
      )}
      {serial ? (
        <FormMultiSelect
          control={control}
          name={`${at}.serial_numbers`}
          label={label}
          options={item.serials.map((value) => ({ value, label: value }))}
        />
      ) : (
        <FormTextField
          control={control}
          name={`${at}.quantity`}
          label={label}
          accessibilityLabel={t('procurement.sendingBack.of', { label, what })}
          keyboardType="decimal-pad"
          ltr
        />
      )}
      {!isZeroDecimal(goesBack(line)) && (
        <>
          {inspecting && (
            <FormTextField
              control={control}
              name={`${at}.finding`}
              label={t('procurement.sendingBack.finding')}
              multiline
              required
            />
          )}
          {item.stocked && (
            <FormRecordPicker
              key={warehouseId}
              control={control}
              name={`${at}.location_id`}
              label={t('procurement.sendingBack.bin')}
              source={form.bins}
              valueLabel={line.location_name || undefined}
              onChosen={(bin) => setValue(`${at}.location_name`, bin?.label ?? '')}
              required
            />
          )}
        </>
      )}
    </AppCard>
  );
}
