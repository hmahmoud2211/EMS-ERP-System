import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { fetchAllPages, resourceQueries } from '@/api';
import { useLocalizedName } from '@/localization';

import {
  branchesApi,
  departmentsApi,
  organizationsApi,
  positionsApi,
  teamsApi,
} from '../api/structureApi';

export const organizations = resourceQueries('organizations', organizationsApi);
export const branches = resourceQueries('branches', branchesApi);
export const departments = resourceQueries('departments', departmentsApi);
export const teams = resourceQueries('teams', teamsApi);
export const positions = resourceQueries('job-positions', positionsApi);

/** Every department, active or not, for the tree: an organization has tens, not thousands. */
export function useAllDepartments(enabled: boolean) {
  return useQuery({
    queryKey: [...departments.keys.lists(), 'all'],
    queryFn: ({ signal }) =>
      fetchAllPages((request) => departmentsApi.list('', request, { limit: 100 }), signal),
    enabled,
  });
}

// Pickers list active records only: an inactive one can't take new people (PERMISSIONS §4).
const ACTIVE = { status: 'active' } as const;

/** The group's organizations to pick from, such as a parent organization. */
export function useOrganizationSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      organizations.source(
        (item) => ({
          id: item.id,
          label: name(item.legal_name_en, item.legal_name_ar),
          description: item.code,
        }),
        ACTIVE,
      ),
    [name],
  );
}

/** Branches to pick from, by name in the interface language, with their code. */
export function useBranchSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      branches.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
        }),
        ACTIVE,
      ),
    [name],
  );
}

/** Departments to pick from, all of them or one branch's. */
export function useDepartmentSource(branchId?: string | null) {
  const name = useLocalizedName();
  return useMemo(
    () =>
      departments.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
        }),
        branchId ? { ...ACTIVE, branch_id: branchId } : ACTIVE,
      ),
    [name, branchId],
  );
}

/** One department's teams to pick from. */
export function useTeamSource(departmentId: string | null) {
  const name = useLocalizedName();
  return useMemo(
    () =>
      teams.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
        }),
        { ...ACTIVE, department_id: departmentId ?? undefined },
      ),
    [name, departmentId],
  );
}

/** Job positions to pick from. */
export function usePositionSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      positions.source(
        (item) => ({
          id: item.id,
          label: name(item.title_en, item.title_ar),
          description: item.code,
        }),
        ACTIVE,
      ),
    [name],
  );
}
