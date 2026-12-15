import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type DataListQuery, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useUpdateMeMutation } from '@/hooks/useUpdateMeMutation';
import { deviceTimeZone, isolateLtr } from '@/localization';

import { filterTimeZones, timeZoneLabel } from '../utils/timeZoneLabel';
import { useTimeZonesQuery } from './useTimeZonesQuery';

/**
 * Chooses the account's time zone from the server's list, searched on the device: the list is
 * short and fixed. Choosing "this device's" clears it, so the app follows the device (D-083).
 */
export function useTimeZoneScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const [search, setSearch] = useState('');
  const zones = useTimeZonesQuery();
  const current = useBootstrapQuery().data?.user.timezone ?? null;
  const update = useUpdateMeMutation();
  const query: DataListQuery<string> = {
    ...zones,
    items: filterTimeZones(zones.data?.items ?? [], search),
    hasNextPage: false,
    isFetchingNextPage: false,
    isFetchNextPageError: false,
    fetchNextPage: () => undefined,
  };
  const choose = (timezone: string | null) => {
    if (update.isPending) return;
    update
      .mutateAsync({ timezone })
      .then(() => {
        toast(t('preferences.saved'));
        if (router.canGoBack()) router.back();
        else router.replace(ROUTES.preferences);
      })
      .catch((error: unknown) => toast(apiErrorMessage(error, t)));
  };
  return {
    query,
    search,
    setSearch,
    clearSearch: () => setSearch(''),
    filtered: search.trim().length > 0,
    current,
    label: (zone: string) => isolateLtr(timeZoneLabel(zone)),
    deviceLabel: t('preferences.deviceTimeZone', {
      zone: isolateLtr(timeZoneLabel(deviceTimeZone())),
    }),
    choose: (zone: string) => choose(zone),
    useDevice: () => choose(null),
  };
}
