import { type Control, useFieldArray, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, CodeAndNames, FormSection } from '@/components';
import { useFormatters } from '@/localization';

import { EMPTY_OPTION, type FieldValues, maxOptions } from '../schemas/fieldSchema';

/** The choices of a list, in order: each named in English, Arabic, or both. */
export function OptionRows({ control }: { control: Control<FieldValues> }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const type = useWatch({ control, name: 'type' });
  const rows = useFieldArray({ control, name: 'options' });
  return (
    <FormSection title={t('formBuilder.options')}>
      {rows.fields.map((row, index) => (
        <AppCard key={row.id}>
          <CodeAndNames
            control={control}
            code={null}
            english={`options.${index}.label_en`}
            arabic={`options.${index}.label_ar`}
            labels={{
              english: t('formBuilder.optionEn', { number: format.number(index + 1) }),
              arabic: t('formBuilder.optionAr', { number: format.number(index + 1) }),
            }}
          />
          {rows.fields.length > 1 && (
            <AppButton
              label={t('formBuilder.removeOption')}
              onPress={() => rows.remove(index)}
              variant="secondary"
            />
          )}
        </AppCard>
      ))}
      {rows.fields.length < maxOptions(type) && (
        <AppButton
          label={t('formBuilder.newOption')}
          icon="plus"
          onPress={() => rows.append(EMPTY_OPTION)}
          variant="secondary"
        />
      )}
    </FormSection>
  );
}
