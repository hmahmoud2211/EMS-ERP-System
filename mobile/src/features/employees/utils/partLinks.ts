import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';

/** What whoever may change a kind of parts can do: add another, or open one in its form. */
export interface PartLinks {
  onAdd?: () => void;
  onEdit?: (id: string) => void;
}

const PARTS = {
  contracts: [ROUTES.newContract, ROUTES.contract, 'contractId'],
  emergencyContacts: [ROUTES.newEmergencyContact, ROUTES.emergencyContact, 'contactId'],
  bankAccounts: [ROUTES.newBankAccount, ROUTES.bankAccount, 'bankAccountId'],
  qualifications: [ROUTES.newQualification, ROUTES.qualification, 'qualificationId'],
  certifications: [ROUTES.newCertification, ROUTES.certification, 'certificationId'],
  experiences: [ROUTES.newExperience, ROUTES.experience, 'experienceId'],
  skills: [ROUTES.newEmployeeSkill, ROUTES.employeeSkill, 'employeeSkillId'],
} as const;

/** The forms of one kind of an employee's parts; none without the grant to change them. */
export function partLinks(
  employeeId: string,
  part: keyof typeof PARTS,
  allowed: boolean,
): PartLinks {
  if (!allowed) return {};
  const [add, open, param] = PARTS[part];
  return {
    onAdd: () => router.push({ pathname: add, params: { employeeId } }),
    onEdit: (id) => router.push({ pathname: open, params: { employeeId, [param]: id } }),
  };
}
