import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { localizedName, useLanguage } from '@/localization';

export interface SessionSummary {
  userId: string;
  displayName: string;
  email: string;
  /** The active organization in the interface language; null when the user has none. */
  organizationName: string | null;
  passwordChangeRequired: boolean;
  mfaEnrollmentRequired: boolean;
}

/** Who is signed in and where, from the bootstrap; null until it arrives. */
export function useSessionSummary(): SessionSummary | null {
  const { data } = useBootstrapQuery();
  const language = useLanguage();
  if (!data) return null;
  const active = data.organizations.find((org) => org.id === data.active_organization_id);
  return {
    userId: data.user.id,
    displayName: data.user.display_name,
    email: data.user.email,
    organizationName: active
      ? localizedName(active.legal_name_en, active.legal_name_ar, language)
      : null,
    passwordChangeRequired: data.password_change_required,
    mfaEnrollmentRequired: data.mfa_enrollment_required,
  };
}
