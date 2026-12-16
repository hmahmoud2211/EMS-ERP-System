import { useMemo } from 'react';

import { useRecordOption } from '@/hooks/useRecordOption';
import { useLocalizedName } from '@/localization';

import {
  branches,
  businessLocations,
  costCenters,
  departments,
  organizations,
  positions,
  teams,
} from './useStructureQueries';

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

/** Branches to pick from. */
export function useBranchSource() {
  const toOption = useRecordOption();
  return useMemo(() => branches.source(toOption, ACTIVE), [toOption]);
}

/** Departments to pick from, all of them or one branch's. */
export function useDepartmentSource(branchId?: string | null) {
  const toOption = useRecordOption();
  return useMemo(
    () => departments.source(toOption, branchId ? { ...ACTIVE, branch_id: branchId } : ACTIVE),
    [toOption, branchId],
  );
}

/** One department's teams to pick from. */
export function useTeamSource(departmentId: string | null) {
  const toOption = useRecordOption();
  return useMemo(
    () => teams.source(toOption, { ...ACTIVE, department_id: departmentId ?? undefined }),
    [toOption, departmentId],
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

/** Cost centers to pick from. */
export function useCostCenterSource() {
  const toOption = useRecordOption();
  return useMemo(() => costCenters.source(toOption, ACTIVE), [toOption]);
}

/** The places people work at, to pick from. */
export function useBusinessLocationSource() {
  const toOption = useRecordOption();
  return useMemo(() => businessLocations.source(toOption, ACTIVE), [toOption]);
}
