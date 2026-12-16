import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { BusinessLocationRead } from '../api/structureApi';
import { businessLocations } from './useStructureQueries';

const MANAGE = 'organizations.locations.manage';

/** The places people work at; each opens in its form. */
export function useBusinessLocationsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useRecordList<BusinessLocationRead>({
    view: 'organizations.view',
    useList: businessLocations.useList,
    describe: (place) => ({
      title: name(place.name_en, place.name_ar),
      subtitle: joinDetails([
        place.code,
        place.branch && name(place.branch.name_en, place.branch.name_ar),
        place.radius_meters !== null &&
          t('organizations.businessLocations.within', {
            meters: format.number(place.radius_meters),
          }),
      ]),
      inactive: place.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.businessLocation, param: 'locationId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newBusinessLocation,
      label: 'organizations.businessLocations.new',
    },
  });
}
