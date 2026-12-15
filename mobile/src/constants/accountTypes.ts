import type { TranslationKey } from '@/localization';

/** The account types (`UserType`, PERMISSIONS §2) by their translated names. */
const ACCOUNT_TYPE_KEYS: Record<string, TranslationKey> = {
  internal: 'profile.types.internal',
  external_customer: 'profile.types.external_customer',
  external_supplier: 'profile.types.external_supplier',
  service: 'profile.types.service',
};

/** An account type's translation key; an unknown one from a newer API shows as it is. */
export function accountTypeKey(type: string): TranslationKey | null {
  return ACCOUNT_TYPE_KEYS[type] ?? null;
}
