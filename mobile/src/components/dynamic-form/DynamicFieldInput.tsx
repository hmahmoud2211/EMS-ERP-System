import type { Control, Path } from 'react-hook-form';

import type { RecordSource } from '@/api/recordSource';
import { useLocalizedName } from '@/localization';

import { FormCheckbox } from '../FormCheckbox';
import { FormCurrencyField } from '../FormCurrencyField';
import { FormDateField } from '../FormDateField';
import { FormDateRangeField } from '../FormDateRangeField';
import { FormFileUpload } from '../FormFileUpload';
import { FormMultiSelect } from '../FormMultiSelect';
import { FormRadioGroup } from '../FormRadioGroup';
import { FormRecordPicker } from '../FormRecordPicker';
import { FormSelect } from '../FormSelect';
import { FormSwitch } from '../FormSwitch';
import { FormTextField } from '../FormTextField';
import { compareDecimals } from './decimals';
import type { DynamicField } from './definition';
import type { DynamicFormValues } from './schema';

/** Where the people and departments a form may name are found, from the caller's feature queries,
 * and where its files go. */
export interface DynamicFormSources<Employee, Department> {
  employee: RecordSource<Employee>;
  department: RecordSource<Department>;
  /** What its files are uploaded for, such as `approvals.attachment`; null where none may be
   * added, as in a preview. */
  filePurpose: string | null;
}

export interface DynamicFieldInputProps<Employee, Department> {
  field: DynamicField;
  control: Control<DynamicFormValues>;
  /** Whether it must be filled in now, `required_when` included. */
  required: boolean;
  sources: DynamicFormSources<Employee, Department>;
  /** The chosen person's or department's name, for a draft being edited. */
  valueLabel?: string;
  disabled?: boolean;
}

/** One field of a dynamic form, as the shared control for its allowlisted type (Rule §14). */
export function DynamicFieldInput<Employee, Department>({
  field,
  control,
  required,
  sources,
  valueLabel,
  disabled = false,
}: DynamicFieldInputProps<Employee, Department>) {
  const named = useLocalizedName();
  const either = (english?: string | null, arabic?: string | null) =>
    english || arabic ? named(english, arabic) : undefined;
  const name = `values.${field.key}` as Path<DynamicFormValues>;
  const label = either(field.label_en, field.label_ar) ?? field.key;
  const helper = either(field.help_en, field.help_ar);
  const common = { control, name, label, required, helper, disabled };
  const options = (field.options ?? []).map((option) => ({
    value: option.value,
    label: either(option.label_en, option.label_ar) ?? option.value,
  }));
  switch (field.type) {
    case 'text':
      return (
        <FormTextField
          {...common}
          editable={!disabled}
          multiline={field.multiline ?? false}
          maxLength={field.max_length ?? 200}
        />
      );
    case 'email':
    case 'phone': {
      const email = field.type === 'email';
      return (
        <FormTextField
          {...common}
          editable={!disabled}
          ltr
          autoCapitalize="none"
          autoCorrect={false}
          keyboardType={email ? 'email-address' : 'phone-pad'}
          textContentType={email ? 'emailAddress' : 'telephoneNumber'}
        />
      );
    }
    case 'number': {
      const negative = field.min == null || (compareDecimals(field.min, '0') ?? 0) < 0;
      const fraction = (field.decimals ?? 0) > 0;
      const pad = fraction ? 'decimal-pad' : 'number-pad';
      return (
        <FormTextField
          {...common}
          editable={!disabled}
          ltr
          keyboardType={negative ? 'numbers-and-punctuation' : pad}
        />
      );
    }
    case 'currency':
      return <FormCurrencyField {...common} currencies={field.currencies ?? []} />;
    case 'date':
    case 'time':
      return <FormDateField {...common} mode={field.type} clearable={!required} />;
    case 'date_range':
      return <FormDateRangeField {...common} />;
    case 'select':
      return <FormSelect {...common} options={options} searchable={field.searchable ?? false} />;
    case 'multi_select':
      return <FormMultiSelect {...common} options={options} />;
    case 'radio':
      return <FormRadioGroup {...common} options={options} />;
    case 'checkbox':
      return <FormCheckbox {...common} description={helper} />;
    case 'switch':
      return <FormSwitch {...common} description={helper} />;
    case 'file':
      return (
        <FormFileUpload
          {...common}
          purpose={sources.filePurpose ?? ''}
          maxFiles={field.max_files ?? 1}
          disabled={disabled || sources.filePurpose === null}
        />
      );
    case 'employee':
      return (
        <FormRecordPicker
          {...common}
          source={sources.employee}
          valueLabel={valueLabel ?? null}
          clearable={!required}
        />
      );
    case 'department':
      return (
        <FormRecordPicker
          {...common}
          source={sources.department}
          valueLabel={valueLabel ?? null}
          clearable={!required}
        />
      );
  }
}
