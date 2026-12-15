import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useLocalizedName } from '@/localization';

import type { OrganizationListItem } from '../api/structureApi';
import { organizations } from './useStructureQueries';

/** The group's organizations (D-013): its companies and legal entities. */
export function useOrganizationsScreen() {
  const name = useLocalizedName();
  return useRecordList<OrganizationListItem>({
    view: 'organizations.view',
    useList: organizations.useList,
    describe: (item) => ({
      title: name(item.legal_name_en, item.legal_name_ar),
      subtitle: joinDetails([item.code, item.country_code, item.base_currency_code]),
      inactive: item.status === 'inactive',
    }),
    open: { permission: 'organizations.view', route: ROUTES.organization, param: 'organizationId' },
    create: {
      permission: 'organizations.create',
      route: ROUTES.newOrganization,
      label: 'organizations.organizations.new',
    },
  });
}
