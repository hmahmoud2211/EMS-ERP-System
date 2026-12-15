import type { Schema } from '@/api';

import { syntheticBootstrap, syntheticUser } from './bootstrap';
import type { MockAnswer } from './mockTransport';

/** One page of a list (API_CONVENTIONS §5); `next` gives it a following page. */
export function page<Item>(items: Item[], next: string | null = null): MockAnswer {
  return {
    status: 200,
    data: { items, page: { limit: 30, next_cursor: next, has_more: next !== null } },
  };
}

/** A signed-in administrator's bootstrap: the given grants, and the modules that show them, with
 * their flags on. */
export function adminBootstrap(
  permissions: Record<string, string>,
  modules: string[] = [],
): MockAnswer {
  const flags = Object.fromEntries(modules.map((module) => [`module.${module}`, true]));
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions,
      modules,
      feature_flags: flags,
      user: syntheticUser(),
    }),
  };
}

/** A synthetic account as `GET /users/{id}` returns it (Rule §25: no real people). */
export function syntheticAccount(
  id: string,
  overrides: Partial<Schema<'UserRead'>> = {},
): Schema<'UserRead'> {
  return {
    id,
    email: `${id}@example.test`,
    display_name: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
    user_type: 'internal',
    status: 'active',
    locked_until: null,
    last_login_at: '2026-03-01T12:00:00Z',
    mfa_enabled: false,
    version: 3,
    email_verified_at: '2026-01-01T12:00:00Z',
    phone: null,
    preferred_locale: null,
    timezone: null,
    must_change_password: false,
    password_changed_at: '2026-01-02T12:00:00Z',
    suspended_reason: null,
    created_at: '2026-01-01T12:00:00Z',
    updated_at: '2026-01-01T12:00:00Z',
    ...overrides,
  };
}
