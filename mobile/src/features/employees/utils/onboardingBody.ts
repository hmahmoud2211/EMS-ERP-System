import type { OnboardingCreate } from '../api/profileApi';
import type { ContractValues } from '../schemas/contractSchemas';
import type { EmployeeValues } from '../schemas/employeeFormSchema';
import type { EmergencyContactsValues, PersonalDetailsValues } from '../schemas/personalSchemas';
import { toFirstContract } from './contractValues';
import { toEmployeeBody } from './employeeValues';
import { toEmergencyContactBody, toPersonalDetailsBody } from './personalValues';

export interface OnboardingValues {
  employee: EmployeeValues;
  contract: ContractValues;
  personal: PersonalDetailsValues;
  contacts: EmergencyContactsValues;
}

/** `OnboardingCreate`. Somebody who may not manage the restricted details sends none, and
 * details left empty aren't recorded as such. */
export function toOnboardingBody(
  { employee, contract, personal, contacts }: OnboardingValues,
  withPersonal: boolean,
): OnboardingCreate {
  const body = { employee: toEmployeeBody(employee), contract: toFirstContract(contract) };
  if (!withPersonal) return body;
  const details = toPersonalDetailsBody(personal);
  return {
    ...body,
    personal_details: Object.values(details).some((value) => value !== null) ? details : null,
    emergency_contacts: contacts.emergency_contacts.map(toEmergencyContactBody),
  };
}
