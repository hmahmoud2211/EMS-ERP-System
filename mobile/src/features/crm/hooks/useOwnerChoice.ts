import { usePeopleSource } from '@/features/employees';
import { usePermissions } from '@/permissions';

interface Owner {
  display_name: string;
}

/**
 * Who is in charge of a record. Whoever may only add or change their own is in charge of it, and
 * so is whoever chooses nobody; choosing somebody else reads the staff directory.
 */
export function useOwnerChoice(permission: string, owner: Owner | null | undefined) {
  const { can, scopeOf } = usePermissions();
  return {
    people: usePeopleSource(),
    ownerLabel: owner?.display_name ?? null,
    choosesOwner: scopeOf(permission) !== 'own' && can('employees.directory.view'),
  };
}
export type OwnerChoice = ReturnType<typeof useOwnerChoice>;
