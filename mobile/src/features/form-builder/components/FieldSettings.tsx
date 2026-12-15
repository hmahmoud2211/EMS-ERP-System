import { type Control, type Path, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormMultiSelect, FormSection, FormSwitch, FormTextField } from '@/components';
import { useCurrencyOptions } from '@/features/settings';
import type { TranslationKey } from '@/localization';

import { type FieldValues, isChoice } from '../schemas/fieldSchema';
import { OptionRows } from './OptionRows';

/** What the chosen type of field takes besides its label, such as a list's options. */
export function FieldSettings({ control }: { control: Control<FieldValues> }) {
  const { t } = useTranslation();
  const currencies = useCurrencyOptions();
  const type = useWatch({ control, name: 'type' });
  const number = (name: Path<FieldValues>, label: TranslationKey, required = true) => (
    <FormTextField
      control={control}
      name={name}
      label={t(label)}
      keyboardType="decimal-pad"
      required={required}
      ltr
    />
  );
  const toggle = (name: Path<FieldValues>, label: TranslationKey, helper?: TranslationKey) => (
    <FormSwitch control={control} name={name} label={t(label)} description={helper && t(helper)} />
  );
  const bounds = (
    <>
      {number('min', 'formBuilder.min', false)}
      {number('max', 'formBuilder.max', false)}
    </>
  );
  return (
    <FormSection>
      {type === 'text' && (
        <>
          {number('max_length', 'formBuilder.maxLength')}
          {toggle('multiline', 'formBuilder.multiline')}
        </>
      )}
      {type === 'number' && (
        <>
          {number('decimals', 'formBuilder.decimals')}
          {bounds}
        </>
      )}
      {type === 'currency' && (
        <>
          <FormMultiSelect
            control={control}
            name="currencies"
            label={t('formBuilder.currencies')}
            options={currencies ?? []}
            required
          />
          {bounds}
          {toggle('is_amount', 'formBuilder.isAmount', 'formBuilder.isAmountHelper')}
        </>
      )}
      {isChoice(type) && <OptionRows control={control} />}
      {type === 'select' && toggle('searchable', 'formBuilder.searchable')}
      {type === 'multi_select' && number('max_items', 'formBuilder.maxItems', false)}
      {type === 'file' && number('max_files', 'formBuilder.maxFiles')}
    </FormSection>
  );
}
