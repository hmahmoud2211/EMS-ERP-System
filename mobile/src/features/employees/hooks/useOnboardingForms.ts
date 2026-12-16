import type { FieldValues, Path, UseFormReturn } from 'react-hook-form';

import { applyApiFieldErrors } from '@/validation/applyApiFieldErrors';
import { renameApiFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { MAX_EMERGENCY_CONTACTS } from '../constants/choices';
import { type ContractValues, createFirstContractSchema } from '../schemas/contractSchemas';
import { createEmployeeSchema } from '../schemas/employeeFormSchema';
import {
  createEmergencyContactsSchema,
  createPersonalDetailsSchema,
  type EmergencyContactsValues,
  type EmergencyContactValues,
  type PersonalDetailsValues,
} from '../schemas/personalSchemas';
import { EMPTY_CONTRACT } from '../utils/contractValues';
import { EMPLOYEE_FIELDS, EMPTY_EMPLOYEE } from '../utils/employeeValues';
import type { OnboardingValues } from '../utils/onboardingBody';
import { EMPTY_EMERGENCY_CONTACT, EMPTY_PERSONAL_DETAILS } from '../utils/personalValues';

const CONTRACT_FIELDS = Object.keys(EMPTY_CONTRACT) as Path<ContractValues>[];
const PERSONAL_FIELDS = Object.keys(EMPTY_PERSONAL_DETAILS) as Path<PersonalDetailsValues>[];
const CONTACT_PARTS = Object.keys(EMPTY_EMERGENCY_CONTACT) as (keyof EmergencyContactValues)[];
const CONTACT_FIELDS: Path<EmergencyContactsValues>[] = Array.from(
  { length: MAX_EMERGENCY_CONTACTS },
  (_, index) => CONTACT_PARTS.map((part) => `emergency_contacts.${index}.${part}` as const),
).flat();
const NO_CONTACTS: EmergencyContactsValues = { emergency_contacts: [] };

/** One step's form, as the wizard deals with it. `prefix` is where the API has its fields. */
function stepOf<Values extends FieldValues>(
  form: UseFormReturn<Values>,
  fields: readonly Path<Values>[],
  prefix = '',
) {
  return {
    form,
    touched: form.formState.isDirty,
    /** The values once they are right, or null with the errors on their fields. */
    check: () =>
      new Promise<Values | null>((resolve) => {
        void form.handleSubmit(resolve, () => resolve(null))();
      }),
    /** Puts the API's errors about this step on its fields; whether there were any. */
    takeErrors: (error: unknown) =>
      applyApiFieldErrors(
        renameApiFields(error, (field) =>
          field.startsWith(prefix) ? field.slice(prefix.length) : '',
        ),
        form.setError,
        fields,
      ),
    /** Goes to the first field found wrong, if any: one can't be shown while its step isn't. */
    showWrong: () => {
      const wrong = fields.find((field) => form.getFieldState(field).invalid);
      if (wrong !== undefined) form.setFocus(wrong);
    },
  };
}

/** The forms of the onboarding wizard, one for each step: those each part has anyway. */
export function useOnboardingForms() {
  const { form: employee } = useApiForm({
    schema: createEmployeeSchema,
    defaultValues: EMPTY_EMPLOYEE,
    apiFields: EMPLOYEE_FIELDS,
  });
  const { form: contract } = useApiForm({
    schema: createFirstContractSchema,
    defaultValues: EMPTY_CONTRACT,
    apiFields: CONTRACT_FIELDS,
  });
  const { form: personal } = useApiForm({
    schema: createPersonalDetailsSchema,
    defaultValues: EMPTY_PERSONAL_DETAILS,
    apiFields: PERSONAL_FIELDS,
  });
  const { form: contacts } = useApiForm({
    schema: createEmergencyContactsSchema,
    defaultValues: NO_CONTACTS,
    apiFields: CONTACT_FIELDS,
  });
  return {
    employee: stepOf(employee, EMPLOYEE_FIELDS, 'employee.'),
    contract: stepOf(contract, CONTRACT_FIELDS, 'contract.'),
    personal: stepOf(personal, PERSONAL_FIELDS, 'personal_details.'),
    contacts: stepOf(contacts, CONTACT_FIELDS),
  };
}

export type OnboardingStep = keyof OnboardingValues;
