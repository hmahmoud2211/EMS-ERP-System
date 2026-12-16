import { type Href, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';

import type { ProfileTab } from './useProfileTabs';

/** The employee a part's form is about, from its route, and the tab it goes back to. */
export function useEmployeeTab(tab: ProfileTab): { employeeId: string; back: Href } {
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  return { employeeId, back: { pathname: ROUTES.employee, params: { employeeId, tab } } };
}
