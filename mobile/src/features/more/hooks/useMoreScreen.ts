import { router } from 'expo-router';

import type { SelectOption } from '@/components';
import type { ModuleEntry } from '@/config/modules';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useConfirmSignOut } from '@/hooks/useConfirmSignOut';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { localizedName, useLanguage } from '@/localization';
import { useAccessibleModules } from '@/permissions';
import { switchOrganization } from '@/providers/session';

/**
 * More (SCREEN_INVENTORY §2): the account, the organization, the settings, the modules placed
 * here and in Administration, About, and sign-out.
 */
export function useMoreScreen() {
  const summary = useSessionSummary();
  const bootstrap = useBootstrapQuery().data;
  const language = useLanguage();
  const confirmSignOut = useConfirmSignOut();
  const workspace = useAccessibleModules('more');
  const administration = useAccessibleModules('admin');
  const organizations: SelectOption<string>[] = (bootstrap?.organizations ?? []).map((org) => ({
    value: org.id,
    label: localizedName(org.legal_name_en, org.legal_name_ar, language),
  }));
  return {
    summary,
    organizations,
    activeOrganizationId: bootstrap?.active_organization_id ?? null,
    switchOrganization: (organizationId: string) => void switchOrganization(organizationId),
    workspace,
    administration,
    openModule: (entry: ModuleEntry) => router.push(entry.route),
    openProfile: () => router.push(ROUTES.profile),
    openPreferences: () => router.push(ROUTES.preferences),
    openSecurity: () => router.push(ROUTES.security),
    openAbout: () => router.push(ROUTES.about),
    confirmSignOut,
  };
}
