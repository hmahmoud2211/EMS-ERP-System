import { resourceApi, type Schema } from '@/api';

export type OrganizationListItem = Schema<'OrganizationListItem'>;
export type OrganizationRead = Schema<'OrganizationRead'>;
export type BranchListItem = Schema<'BranchListItem'>;
export type BranchRead = Schema<'BranchRead'>;
export type DepartmentRead = Schema<'DepartmentRead'>;
export type TeamRead = Schema<'TeamRead'>;
export type PositionRead = Schema<'JobPositionRead'>;
export type CostCenterRead = Schema<'CostCenterRead'>;
export type BusinessLocationRead = Schema<'BusinessLocationRead'>;

/**
 * The organization structure (PERMISSIONS §4): the group's organizations, and the active
 * organization's branches, departments, teams, and job positions, each sorted by code. Used only
 * through this feature's hooks (Rule §8).
 */
export const organizationsApi = resourceApi<
  OrganizationListItem,
  OrganizationRead,
  Schema<'OrganizationCreate'>,
  Schema<'OrganizationUpdate'>
>('/organizations', 'code');

export const branchesApi = resourceApi<
  BranchListItem,
  BranchRead,
  Schema<'BranchCreate'>,
  Schema<'BranchUpdate'>
>('/branches', 'code');

export const departmentsApi = resourceApi<
  DepartmentRead,
  DepartmentRead,
  Schema<'DepartmentCreate'>,
  Schema<'DepartmentUpdate'>
>('/departments', 'code');

export const teamsApi = resourceApi<TeamRead, TeamRead, Schema<'TeamCreate'>, Schema<'TeamUpdate'>>(
  '/teams',
  'code',
);

export const positionsApi = resourceApi<
  PositionRead,
  PositionRead,
  Schema<'JobPositionCreate'>,
  Schema<'JobPositionUpdate'>
>('/job-positions', 'code');

/** What money is spent for (D-095): departments and journal lines refer to them. */
export const costCentersApi = resourceApi<
  CostCenterRead,
  CostCenterRead,
  Schema<'CostCenterCreate'>,
  Schema<'CostCenterUpdate'>
>('/cost-centers', 'code');

/** The places people work at (D-102): their schedules and check-ins refer to them. */
export const businessLocationsApi = resourceApi<
  BusinessLocationRead,
  BusinessLocationRead,
  Schema<'BusinessLocationCreate'>,
  Schema<'BusinessLocationUpdate'>
>('/business-locations', 'code');
