import { useQuery } from '@tanstack/react-query';

import { bootstrapKeys } from '@/hooks/useBootstrapQuery';

import { currenciesApi } from '../api/currenciesApi';
import { sequencesApi } from '../api/sequencesApi';
import { settingsApi } from '../api/settingsApi';

export const settingsKeys = {
  all: ['settings'] as const,
  featureFlags: ['settings', 'feature-flags'] as const,
  modules: ['settings', 'modules'] as const,
  passwordPolicy: ['settings', 'password-policy'] as const,
  branding: ['settings', 'branding'] as const,
  currencies: ['settings', 'currencies'] as const,
  sequences: ['settings', 'sequences'] as const,
};

/**
 * What a change refreshes: the setting, and the bootstrap, which carries the modules, flags,
 * and branding the whole app follows (MODULE_REGISTRY §1).
 */
export const refreshAfter = (key: readonly string[]) => [key, bootstrapKeys.all] as const;

export function useFeatureFlagsQuery(enabled: boolean) {
  return useQuery({
    queryKey: settingsKeys.featureFlags,
    queryFn: ({ signal }) => settingsApi.featureFlags(signal),
    enabled,
  });
}

export function useModuleSettingsQuery(enabled: boolean) {
  return useQuery({
    queryKey: settingsKeys.modules,
    queryFn: ({ signal }) => settingsApi.modules(signal),
    enabled,
  });
}

export function usePasswordPolicyQuery(enabled: boolean) {
  return useQuery({
    queryKey: settingsKeys.passwordPolicy,
    queryFn: ({ signal }) => settingsApi.passwordPolicy(signal),
    enabled,
  });
}

export function useBrandingQuery(enabled: boolean) {
  return useQuery({
    queryKey: settingsKeys.branding,
    queryFn: ({ signal }) => settingsApi.branding(signal),
    enabled,
  });
}

export function useCurrenciesQuery(enabled: boolean) {
  return useQuery({
    queryKey: settingsKeys.currencies,
    queryFn: ({ signal }) => currenciesApi.list(signal),
    enabled,
  });
}

export function useSequencesQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...settingsKeys.sequences, 'list'],
    queryFn: ({ signal }) => sequencesApi.list(signal),
    enabled,
  });
}

export function useSequenceQuery(documentType: string, enabled: boolean) {
  return useQuery({
    queryKey: [...settingsKeys.sequences, 'detail', documentType],
    queryFn: ({ signal }) => sequencesApi.get(documentType, signal),
    enabled,
  });
}
