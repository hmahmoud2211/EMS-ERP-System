import { router } from 'expo-router';

import type { SelectOption } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useConfirmSignOut } from '@/hooks/useConfirmSignOut';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { localizedName, useLanguage } from '@/localization';
import { switchOrganization } from '@/providers/session';

/** The Profile tab (SCREEN_INVENTORY §2, D-116): the account, the organization, the settings, About,
 * and sign-out. */
export function useMoreScreen() {
  const summary = useSessionSummary();
  const bootstrap = useBootstrapQuery().data;
  const language = useLanguage();
  const confirmSignOut = useConfirmSignOut();
  const organizations: SelectOption<string>[] = (bootstrap?.organizations ?? []).map((org) => ({
    value: org.id,
    label: localizedName(org.legal_name_en, org.legal_name_ar, language),
  }));
  return {
    summary,
    organizations,
    activeOrganizationId: bootstrap?.active_organization_id ?? null,
    switchOrganization: (organizationId: string) => void switchOrganization(organizationId),
    openProfile: () => router.push(ROUTES.profile),
    openPreferences: () => router.push(ROUTES.preferences),
    openSecurity: () => router.push(ROUTES.security),
    openAbout: () => router.push(ROUTES.about),
    confirmSignOut,
  };
}
