import { useQuery } from '@tanstack/react-query';

import { fetchAllPages, resourceQueries } from '@/api';

import {
  branchesApi,
  costCentersApi,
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
export const costCenters = resourceQueries('cost-centers', costCentersApi);

/** Every department, active or not, for the tree: an organization has tens, not thousands. */
export function useAllDepartments(enabled: boolean) {
  return useQuery({
    queryKey: [...departments.keys.lists(), 'all'],
    queryFn: ({ signal }) =>
      fetchAllPages((request) => departmentsApi.list('', request, { limit: 100 }), signal),
    enabled,
  });
}

/** Every cost center, for the tree. */
export function useAllCostCenters(enabled: boolean) {
  return useQuery({
    queryKey: [...costCenters.keys.lists(), 'all'],
    queryFn: ({ signal }) =>
      fetchAllPages((request) => costCentersApi.list('', request, { limit: 100 }), signal),
    enabled,
  });
}
