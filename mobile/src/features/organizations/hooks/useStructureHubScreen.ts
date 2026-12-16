import { ROUTES } from '@/config/routes';
import { type HubLink, useHubSections } from '@/hooks/useHubSections';

const VIEW = ['organizations.view'];

const LINKS: readonly HubLink[] = [
  {
    key: 'organizations',
    title: 'organizations.organizations.title',
    route: ROUTES.organizations,
    icon: 'domain',
    permissions: VIEW,
  },
  {
    key: 'branches',
    title: 'organizations.branches.title',
    route: ROUTES.branches,
    icon: 'office-building-outline',
    permissions: VIEW,
  },
  {
    key: 'departments',
    title: 'organizations.departments.title',
    route: ROUTES.departments,
    icon: 'sitemap-outline',
    permissions: VIEW,
  },
  {
    key: 'positions',
    title: 'organizations.positions.title',
    route: ROUTES.positions,
    icon: 'briefcase-outline',
    permissions: VIEW,
  },
  {
    key: 'businessLocations',
    title: 'organizations.businessLocations.title',
    route: ROUTES.businessLocations,
    icon: 'map-marker-radius-outline',
    permissions: VIEW,
  },
  {
    key: 'costCenters',
    title: 'organizations.costCenters.title',
    route: ROUTES.costCenters,
    icon: 'chart-tree',
    permissions: VIEW,
  },
];

/** The organization structure's sections (`organizations.view`); teams open from a department. */
export function useStructureHubScreen() {
  return useHubSections(LINKS);
}
