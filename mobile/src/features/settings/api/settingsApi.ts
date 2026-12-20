import { apiClient, type Schema } from '@/api';

export type FeatureFlagRead = Schema<'FeatureFlagRead'>;
export type ModuleSettingRead = Schema<'ModuleSettingRead'>;
export type PasswordPolicyRead = Schema<'PasswordPolicyRead'>;
export type PasswordPolicyUpdate = Schema<'PasswordPolicyUpdate'>;
export type BrandingRead = Schema<'BrandingRead'>;
export type BrandingUpdate = Schema<'BrandingUpdate'>;

/** A flag's choice: on, off, or `null` to follow the level above (D-074). */
export type FlagChoice = boolean | null;

async function get<Result>(url: string, signal?: AbortSignal): Promise<Result> {
  const { data } = await apiClient.get<Result>(url, { signal });
  return data;
}

async function put<Result>(url: string, body: unknown): Promise<Result> {
  const { data } = await apiClient.put<Result>(url, body);
  return data;
}

/**
 * The organization's configuration (PERMISSIONS §4.1): reading needs `settings.view`, each change
 * its own `manage` grant. The API is the authority; these return its answer.
 */
export const settingsApi = {
  featureFlags: (signal?: AbortSignal) => get<FeatureFlagRead[]>('/feature-flags', signal),
  chooseFlag: (key: string, enabled: FlagChoice) =>
    put<FeatureFlagRead>(`/feature-flags/${encodeURIComponent(key)}`, { enabled }),
  /** The choice every organization inherits; the API needs an `all` grant. */
  chooseFlagDefault: (key: string, enabled: FlagChoice) =>
    put<FeatureFlagRead>(`/feature-flags/${encodeURIComponent(key)}/deployment-default`, {
      enabled,
    }),
  modules: (signal?: AbortSignal) => get<ModuleSettingRead[]>('/module-settings', signal),
  switchModule: (moduleId: string, enabled: boolean) =>
    put<ModuleSettingRead>(`/module-settings/${encodeURIComponent(moduleId)}`, { enabled }),
  passwordPolicy: (signal?: AbortSignal) => get<PasswordPolicyRead>('/password-policy', signal),
  /** Replaces the whole policy; the API asks for a recent sign-in first (step-up). */
  replacePasswordPolicy: (body: PasswordPolicyUpdate) =>
    put<PasswordPolicyRead>('/password-policy', body),
  branding: (signal?: AbortSignal) => get<BrandingRead>('/branding', signal),
  replaceBranding: (body: BrandingUpdate) => put<BrandingRead>('/branding', body),
  /** The caller's own upload for `settings.logo`; it replaces the logo before it (D-127). */
  setLogo: (fileId: string) => put<BrandingRead>('/branding/logo', { file_id: fileId }),
  removeLogo: async () => {
    await apiClient.delete('/branding/logo');
  },
};
