import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { DataListQuery } from '@/api';
import type { AppTab } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { RequestStatus } from '../api/requestsApi';
import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import {
  corrections,
  overtime,
  ownCorrections,
  ownOvertime,
  useIsEmployee,
} from './useAttendanceQueries';
import { type RequestItem, useRequestText } from './useRequestText';

type View = 'mine' | 'all';

const STATUSES: readonly RequestStatus[] = [
  'in_review',
  'returned',
  'approved',
  'rejected',
  'cancelled',
];
const LISTS = {
  corrections: { mine: ownCorrections, all: corrections },
  overtime: { mine: ownOvertime, all: overtime },
};

/** The corrections, or the overtime, that the user asked for, and those of the employees whose
 * attendance they may see. */
export function useRequestList(kind: RequestKind) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const text = useRequestText();
  const { can, moduleOn } = usePermissions();
  const allowed = moduleOn('attendance');
  const employee = useIsEmployee(allowed);
  const tabs: AppTab<View>[] = [];
  if (employee) tabs.push({ value: 'mine', label: t('attendance.requests.mine') });
  if (can('attendance.view')) tabs.push({ value: 'all', label: t('attendance.requests.all') });
  const [chosen, setView] = useState<View | null>(null);
  const view = tabs.find((tab) => tab.value === chosen)?.value ?? tabs[0]?.value ?? null;
  const search = useListSearch();
  const status = useStatusFilter(STATUSES);
  const routes = REQUEST_KINDS[kind];
  const own = view === 'mine';
  const list = LISTS[kind][view ?? 'mine'];
  const query: DataListQuery<RequestItem> = list.useList(
    search.term,
    allowed && view !== null,
    status.filters,
  );
  return {
    allowed: allowed && view !== null,
    tabs: { tabs, value: view ?? 'mine', onChange: setView },
    search,
    query,
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    onClearFilters: () => {
      search.clear();
      status.clear();
    },
    row: (item: RequestItem) => {
      const texts = {
        title: own ? text.date(item) : text.employee(item),
        subtitle: joinDetails([
          !own && text.date(item),
          text.asked(item),
          text.entered(item) && t('attendance.entries.origin'),
        ]),
        meta: item.reason,
      };
      return {
        ...texts,
        status: item.status,
        accessibilityLabel: [texts.title, texts.subtitle, texts.meta, label(item.status)].join(
          t('app.listSeparator'),
        ),
        onPress: () => router.push({ pathname: routes.open, params: { [routes.param]: item.id } }),
      };
    },
    // Without approvals there is nobody to ask.
    create:
      own && moduleOn('approvals')
        ? {
            label: t(`attendance.${kind}.new`),
            // A correction is of one day, which is chosen first.
            onPress: () =>
              router.push(kind === 'corrections' ? ROUTES.ownAttendanceDays : routes.create),
          }
        : null,
  };
}
