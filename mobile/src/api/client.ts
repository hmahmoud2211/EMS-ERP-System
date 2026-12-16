import {
  type AxiosAdapter,
  type AxiosInstance,
  create,
  type InternalAxiosRequestConfig,
  isAxiosError,
} from 'axios';
import { randomUUID } from 'expo-crypto';

import { currentLanguage } from '@/localization';

import { API_TIMEOUT_MS, clientHeaders, resolveApiBaseUrl } from './config';
import { toApiError } from './errors';
import { createRefresher } from './refresh';
import type { ApiBinding, SessionEndReason } from './session';

export interface ApiClientOptions {
  baseURL: string;
  timeout?: number;
  /** Replaces the network transport, for tests. */
  adapter?: AxiosAdapter;
}

export interface ApiClient {
  http: AxiosInstance;
  /** Connects the session and the app's handlers; returns the disconnect. */
  connect(binding: ApiBinding): () => void;
  /** Renews the access token, sharing a refresh already under way (used at start). */
  refresh(): Promise<string | null>;
}

// Answers after which the session can't continue (SECURITY §3.5).
// Axios copies unknown keys into the config of a retry, so the mark survives it.
interface RetriableConfig extends InternalAxiosRequestConfig {
  retriedAfterRefresh?: boolean;
}

const ENDS_SESSION: Readonly<Record<string, SessionEndReason>> = {
  token_invalid: 'token_invalid',
  account_suspended: 'account_suspended',
};

function bearer(token: string): string {
  return `Bearer ${token}`;
}

/** The one HTTP client of the app (Rule §8): headers, token refresh, and `ApiError`. */
export function createApiClient(options: ApiClientOptions): ApiClient {
  let binding: ApiBinding = { session: null };
  const base = {
    baseURL: options.baseURL,
    timeout: options.timeout ?? API_TIMEOUT_MS,
    adapter: options.adapter,
    headers: { Accept: 'application/json', ...clientHeaders() },
    // Several values of one filter repeat its name (API_CONVENTIONS §6).
    paramsSerializer: { indexes: null },
  };
  const http = create(base);
  // The refresh goes around the interceptors, so it can't trigger itself.
  const transport = create(base);
  transport.interceptors.request.use((config) => {
    config.headers.set('Accept-Language', currentLanguage());
    return config;
  });
  const refresh = createRefresher(transport, () => binding.session);

  http.interceptors.request.use(async (config) => {
    const session = binding.session;
    // Opened without a network, the session is renewed by the first request that gets through.
    const token = session?.awaitsToken() ? await refresh() : session?.accessToken();
    config.headers.set('Accept-Language', currentLanguage());
    config.headers.set('X-Request-ID', randomUUID());
    if (token) config.headers.set('Authorization', bearer(token));
    const organizationId = session?.organizationId();
    if (organizationId && !config.headers.has('X-Organization-ID')) {
      config.headers.set('X-Organization-ID', organizationId);
    }
    return config;
  });

  http.interceptors.response.use(undefined, async (error: unknown) => {
    const apiError = toApiError(error);
    const config: RetriableConfig | undefined = isAxiosError(error) ? error.config : undefined;
    if (apiError.code === 'token_expired' && config && !config.retriedAfterRefresh) {
      config.retriedAfterRefresh = true;
      // A request sent before another one's refresh finished only needs the newer token.
      const sent = config.headers.get('Authorization');
      const current = binding.session?.accessToken();
      const token = current && bearer(current) !== sent ? current : await refresh();
      if (token) return http.request(config);
    }
    const ended = ENDS_SESSION[apiError.code];
    if (ended) binding.session?.end(ended);
    if (apiError.code === 'client_upgrade_required') binding.onUpgradeRequired?.();
    throw apiError;
  });

  return {
    http,
    refresh,
    connect(next) {
      binding = next;
      return () => {
        if (binding === next) binding = { session: null };
      };
    },
  };
}

export const api = createApiClient({
  baseURL: resolveApiBaseUrl(process.env.EXPO_PUBLIC_API_URL, __DEV__),
});

/** For the feature services (`usersApi`, ...); never called from screens or components. */
export const apiClient = api.http;
