import type { UseQueryResult } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { wallTimeOf } from '@/utils/zonedTime';

import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';

/** One correction or overtime request: the API shows it to whoever asked, to whoever sees their
 * attendance, and to whoever is asked to approve it. */
export function useRequestDetailScreen<Read>(
  kind: RequestKind,
  useRecord: (id: string, enabled: boolean) => UseQueryResult<Read>,
) {
  const { t } = useTranslation();
  const { moduleOn } = usePermissions();
  const params = useLocalSearchParams<Record<string, string>>();
  const allowed = moduleOn('attendance');
  const query = useRecord(params[REQUEST_KINDS[kind].param] ?? '', allowed);
  return {
    allowed,
    title: t(`attendance.${kind}.one`),
    query,
    request: query.data,
    today: wallTimeOf(new Date(), useTimeZone()).date,
  };
}
