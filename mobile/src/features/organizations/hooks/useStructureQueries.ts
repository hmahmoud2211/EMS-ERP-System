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

export const organizations = resourceQueries('organizations', organizationsApi);
export const branches = resourceQueries('branches', branchesApi);
export const departments = resourceQueries('departments', departmentsApi);
export const teams = resourceQueries('teams', teamsApi);
export const positions = resourceQueries('job-positions', positionsApi);
export const costCenters = resourceQueries('cost-centers', costCentersApi);
export const businessLocations = resourceQueries('business-locations', businessLocationsApi);
