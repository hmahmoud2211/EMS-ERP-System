import type { Bootstrap } from '@/api';

export const ORG_ID = '00000000-0000-4000-8000-000000000001';

/** A synthetic account as the bootstrap returns it, with `overrides` on top. */
export function syntheticUser(overrides: Partial<Bootstrap['user']> = {}): Bootstrap['user'] {
  return {
    id: '00000000-0000-4000-8000-0000000000aa',
    email: 'test.user@ems-demo.example',
    email_verified_at: null,
    display_name: 'Test User (synthetic)',
    phone: null,
    user_type: 'internal',
    preferred_locale: null,
    timezone: null,
    theme_preference: null,
    must_change_password: false,
    password_changed_at: null,
    last_login_at: null,
    mfa_enabled: false,
    version: 1,
    ...overrides,
  };
}

/** A synthetic bootstrap (Rule §25: no real people or companies), with `overrides` on top. */
export function syntheticBootstrap(overrides: Partial<Bootstrap> = {}): Bootstrap {
  return {
    user: syntheticUser(),
    organizations: [
      { id: ORG_ID, code: 'DEMO', legal_name_en: 'Demo Company', legal_name_ar: 'شركة تجريبية' },
    ],
    active_organization_id: ORG_ID,
    permissions: {},
    password_change_required: false,
    mfa_enrollment_required: false,
    modules: [],
    feature_flags: {},
    branding: { primary_color: null, secondary_color: null, logo_file_id: null },
    ...overrides,
  };
}

/** Tokens as `POST /auth/login` and `/auth/refresh` return them. */
export function syntheticTokens(access = 'access-1') {
  return {
    access_token: access,
    token_type: 'Bearer' as const,
    expires_in: 900,
    refresh_token: `refresh-${access}`,
    session_id: 'session-1',
  };
}
