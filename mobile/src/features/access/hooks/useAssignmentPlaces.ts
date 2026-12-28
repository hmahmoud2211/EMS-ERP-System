import { usePermissions } from '@/permissions';

import { ASSIGNMENT_PLACES } from '../schemas/assignRoleSchema';

/** Where the user can give a role: over one project only when they see projects, and the
 * organization uses them (D-139). */
export function useAssignmentPlaces() {
  const { can, moduleOn } = usePermissions();
  const projects = moduleOn('projects') && can('projects.view');
  return ASSIGNMENT_PLACES.filter((place) => place !== 'project' || projects);
}
