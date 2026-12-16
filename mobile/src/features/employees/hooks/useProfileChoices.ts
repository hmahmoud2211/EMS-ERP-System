import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';

import {
  GENDERS,
  MARITAL_STATUSES,
  NUMBER_TYPES,
  QUALIFICATION_LEVELS,
  RELATIONSHIPS,
  SKILL_KINDS,
  SKILL_LEVELS,
} from '../constants/choices';

function optionsOf<Value extends string>(
  values: readonly Value[],
  label: (value: Value) => string,
) {
  return values.map((value): SelectOption<Value> => ({ value, label: label(value) }));
}

/** The fixed lists of the HR record, labelled. A choice that may stay open starts with "Not
 * given", whose value is `''`. */
export function useProfileChoices() {
  const { t } = useTranslation();
  return useMemo(() => {
    const notGiven: SelectOption<''> = { value: '', label: t('forms.notGiven') };
    return {
      genders: [notGiven, ...optionsOf(GENDERS, (value) => t(`employees.genders.${value}`))],
      maritalStatuses: [
        notGiven,
        ...optionsOf(MARITAL_STATUSES, (value) => t(`employees.maritalStatuses.${value}`)),
      ],
      skillLevels: [
        notGiven,
        ...optionsOf(SKILL_LEVELS, (value) => t(`employees.skillLevels.${value}`)),
      ],
      relationships: optionsOf(RELATIONSHIPS, (value) => t(`employees.relationships.${value}`)),
      qualificationLevels: optionsOf(QUALIFICATION_LEVELS, (value) =>
        t(`employees.qualificationLevels.${value}`),
      ),
      skillKinds: optionsOf(SKILL_KINDS, (value) => t(`employees.skillKinds.${value}`)),
      numberTypes: optionsOf(NUMBER_TYPES, (value) => t(`employees.numberTypes.${value}`)),
    };
  }, [t]);
}
