import { type Control, type UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  FormCurrencyField,
  FormRadioGroup,
  FormRecordPicker,
  FormTextField,
} from '@/components';

import { useLineSources } from '../hooks/useLineSources';
import type { EntryValues, LineValues } from '../schemas/entrySchema';

export interface EntryLineFieldsProps {
  control: Control<EntryValues>;
  setValue: UseFormSetValue<EntryValues>;
  index: number;
  line: LineValues;
  currencies: readonly string[];
  onClose: () => void;
  onRemove: () => void;
}

/** The line being written: its account, its side, its amount, and what it is counted by. */
export function EntryLineFields({
  control,
  setValue,
  index,
  line,
  currencies,
  onClose,
  onRemove,
}: EntryLineFieldsProps) {
  const { t } = useTranslation();
  const { accounts, costCenters, sides } = useLineSources();
  return (
    <AppCard>
      <FormRecordPicker
        control={control}
        name={`lines.${index}.account_id`}
        label={t('finance.accounts.one')}
        source={accounts}
        valueLabel={line.account_name}
        onChosen={(option) => setValue(`lines.${index}.account_name`, option?.label ?? '')}
        required
      />
      <FormRadioGroup
        control={control}
        name={`lines.${index}.side`}
        label={t('finance.entries.lines.side')}
        options={sides}
        required
      />
      <FormCurrencyField
        control={control}
        name={`lines.${index}.money`}
        label={t('finance.entries.lines.amount')}
        currencies={currencies}
        required
      />
      {costCenters && (
        <FormRecordPicker
          control={control}
          name={`lines.${index}.cost_center_id`}
          label={t('organizations.departments.costCenter')}
          source={costCenters}
          valueLabel={line.cost_center_name}
          onChosen={(option) => setValue(`lines.${index}.cost_center_name`, option?.label ?? '')}
          clearable
        />
      )}
      <FormTextField
        control={control}
        name={`lines.${index}.description`}
        label={t('finance.entries.lines.description')}
      />
      <AppButton label={t('actions.done')} onPress={onClose} variant="secondary" />
      <AppButton label={t('finance.entries.lines.remove')} onPress={onRemove} variant="tertiary" />
    </AppCard>
  );
}
