import { resourceQueries } from '@/api';

import {
  branchesApi,
  businessLocationsApi,
  costCentersApi,
  departmentsApi,
  organizationsApi,
  positionsApi,
  teamsApi,
} from '../api/structureApi';

export const organizations = resourceQueries('organizations', organizationsApi, { counted: true });
export const branches = resourceQueries('branches', branchesApi, { counted: true });
export const departments = resourceQueries('departments', departmentsApi);
export const teams = resourceQueries('teams', teamsApi, { counted: true });
export const positions = resourceQueries('job-positions', positionsApi, { counted: true });
export const costCenters = resourceQueries('cost-centers', costCentersApi);
export const businessLocations = resourceQueries('business-locations', businessLocationsApi, {
  counted: true,
});
