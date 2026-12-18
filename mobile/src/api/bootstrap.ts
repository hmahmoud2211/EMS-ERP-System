import { z } from 'zod';

import { apiClient } from './client';
import { ApiError } from './errors';

const nullableText = z.string().nullable();

/**
 * `GET /me/bootstrap`, checked against `contracts/bootstrap.schema.json` (Rule §4). Enum values
 * are read as text, so a value added later in v1 doesn't break older apps (API_CONVENTIONS §1).
 */
export const bootstrapSchema = z.object({
  user: z.object({
    id: z.string(),
    email: z.string(),
    email_verified_at: nullableText,
    display_name: z.string(),
    phone: nullableText,
    user_type: z.string(),
    preferred_locale: nullableText,
    timezone: nullableText,
    theme_preference: nullableText,
    must_change_password: z.boolean(),
    password_changed_at: nullableText,
    last_login_at: nullableText,
    mfa_enabled: z.boolean(),
    version: z.number().int(),
  }),
  organizations: z.array(
    z.object({
      id: z.string(),
      code: z.string(),
      legal_name_en: nullableText,
      legal_name_ar: nullableText,
    }),
  ),
  active_organization_id: nullableText,
  permissions: z.record(z.string(), z.string()),
  password_change_required: z.boolean(),
  mfa_enrollment_required: z.boolean(),
  modules: z.array(z.string()),
  feature_flags: z.record(z.string(), z.boolean()),
  branding: z.object({
    primary_color: nullableText,
    secondary_color: nullableText,
    logo_file_id: nullableText,
  }),
});

export type Bootstrap = z.infer<typeof bootstrapSchema>;

/** The account, its organizations, and the active one's permissions, modules, flags, branding. */
export async function fetchBootstrap(signal?: AbortSignal): Promise<Bootstrap> {
  const { data } = await apiClient.get<unknown>('/me/bootstrap', { signal });
  const parsed = bootstrapSchema.safeParse(data);
  if (!parsed.success) throw new ApiError({ kind: 'unexpected', code: 'invalid_response' });
  return parsed.data;
}
