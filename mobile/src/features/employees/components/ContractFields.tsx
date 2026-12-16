import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormDateField, FormRecordPicker, FormTextField } from '@/components';

import type { useEmploymentTypeSource } from '../hooks/useSetupQueries';
import type { ContractValues } from '../schemas/contractSchemas';
import { PapersField } from './PapersField';

export interface ContractFieldsProps {
  control: Control<ContractValues>;
  types: ReturnType<typeof useEmploymentTypeSource>;
  /** The recorded type's name, until another is chosen. */
  typeLabel?: string | null;
  /** A new employee's contract: it may start on the day they join, and hasn't ended early. */
  first?: boolean;
}

/** A contract's terms (D-100), in its own form and when somebody joins. */
export function ContractFields({ control, types, typeLabel, first = false }: ContractFieldsProps) {
  const { t } = useTranslation();
  const text = (key: 'startsOnHelper' | 'endsOnHelper' | 'endedOnHelper') =>
    t(`employees.contracts.${key}`);
  return (
    <>
      <FormRecordPicker
        control={control}
        name="employment_type_id"
        label={t('employees.contracts.type')}
        source={types}
        valueLabel={typeLabel}
        required
      />
      <FormTextField
        control={control}
        name="reference"
        label={t('employees.contracts.reference')}
        autoComplete="off"
        ltr
      />
      <FormDateField
        control={control}
        name="starts_on"
        label={t('employees.contracts.startsOn')}
        helper={first ? text('startsOnHelper') : undefined}
        required={!first}
        clearable={first}
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('employees.contracts.endsOn')}
        helper={text('endsOnHelper')}
        clearable
      />
      {!first && (
        <FormDateField
          control={control}
          name="ended_on"
          label={t('employees.contracts.endedOn')}
          helper={text('endedOnHelper')}
          clearable
        />
      )}
      <FormDateField
        control={control}
        name="probation_ends_on"
        label={t('employees.contracts.probation')}
        clearable
      />
      <FormTextField
        control={control}
        name="notice_days"
        label={t('employees.contracts.notice')}
        keyboardType="number-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="remind_days_before"
        label={t('employees.parts.remind')}
        helper={t('employees.parts.remindHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
      <PapersField control={control} name="file_ids" />
    </>
  );
}
