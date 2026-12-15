import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { AppIconName } from '@/components';
import { type AppRoute, ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

const SECTIONS = [
  { key: 'organizations', route: ROUTES.organizations, icon: 'domain' },
  { key: 'branches', route: ROUTES.branches, icon: 'office-building-outline' },
  { key: 'departments', route: ROUTES.departments, icon: 'sitemap-outline' },
  { key: 'positions', route: ROUTES.positions, icon: 'briefcase-outline' },
] as const satisfies readonly { key: string; route: AppRoute; icon: AppIconName }[];

/** The organization structure's sections (`organizations.view`); teams open from a department. */
export function useStructureHubScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  return {
    allowed: can('organizations.view'),
    sections: SECTIONS.map(({ key, route, icon }) => ({
      key,
      icon,
      title: t(`organizations.${key}.title`),
      open: () => router.push(route),
    })),
  };
}
