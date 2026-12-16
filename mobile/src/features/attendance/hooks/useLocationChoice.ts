import { useBusinessLocationSource } from '@/features/organizations';
import { usePermissions } from '@/permissions';

/** The organization's places to choose from, for whoever may see its structure: null for
 * everybody else, whose plan says where they work. */
export function useLocationChoice() {
  const { can } = usePermissions();
  const source = useBusinessLocationSource();
  return can('organizations.view') ? source : null;
}
