import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { isApiError } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import type { PartLinks } from '../utils/partLinks';
import { useDescribeEmployee } from './useDescribeEmployee';
import { useOwnProfileQuery } from './useProfileQueries';
import { useProfileTabs } from './useProfileTabs';

const ALL_TABS = { record: true, contracts: true, personal: true, career: true } as const;

/** The user's own HR record: theirs to read whole, and to change how to reach them and who to
 * call in an emergency. It needs no grant; an account that is no employee's has none. */
export function useOwnEmploymentScreen() {
  const { t } = useTranslation();
  const describe = useDescribeEmployee();
  const allowed = usePermissions().moduleOn('employees');
  const query = useOwnProfileQuery(allowed);
  const profile = query.data;
  const contacts: PartLinks = {
    onAdd: () => router.push(ROUTES.newOwnEmergencyContact),
    onEdit: (contactId) =>
      router.push({ pathname: ROUTES.ownEmergencyContact, params: { contactId } }),
  };
  return {
    allowed,
    query,
    none: isApiError(query.error) && query.error.status === 404,
    tabs: useProfileTabs(ALL_TABS),
    profile: profile && {
      ...profile,
      text: describe.employee(profile.employee),
      record: describe.record(profile.employee),
    },
    contacts,
    editContactDetails: {
      label: t('employees.own.editContact'),
      onPress: () => router.push(ROUTES.ownContactDetails),
    },
  };
}
