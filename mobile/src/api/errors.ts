import { isAxiosError, isCancel } from 'axios';
import { z } from 'zod';

/** Where a request failed: an answer from the API, or no answer at all. */
export type ApiErrorKind = 'response' | 'network' | 'timeout' | 'cancelled' | 'unexpected';

export interface ApiFieldError {
  field: string;
  code: string;
  message: string;
  params: Record<string, unknown>;
}

interface ApiErrorInit {
  kind: ApiErrorKind;
  code: string;
  status?: number | null;
  serverMessage?: string | null;
  details?: ApiFieldError[];
  requestId?: string | null;
  retryAfterSeconds?: number | null;
}

/** Every failed request, normalized (API_CONVENTIONS §7). Branch on `code`, never on a message. */
export class ApiError extends Error {
  override readonly name = 'ApiError';
  readonly kind: ApiErrorKind;
  readonly code: string;
  readonly status: number | null;
  /** The API's message in the request's language; null when the answer had no error envelope. */
  readonly serverMessage: string | null;
  readonly details: readonly ApiFieldError[];
  readonly requestId: string | null;
  readonly retryAfterSeconds: number | null;

  constructor(init: ApiErrorInit) {
    super(init.code);
    this.kind = init.kind;
    this.code = init.code;
    this.status = init.status ?? null;
    this.serverMessage = init.serverMessage ?? null;
    this.details = init.details ?? [];
    this.requestId = init.requestId ?? null;
    this.retryAfterSeconds = init.retryAfterSeconds ?? null;
  }
}

/** Whether there is nothing of the kind asked for, such as no employee behind the account. */
export function isNotFound(error: unknown): boolean {
  return isApiError(error) && error.status === 404;
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

const envelopeSchema = z.object({
  error: z.object({
    code: z.string().min(1),
    message: z.string(),
    details: z
      .array(
        z.object({
          field: z.string(),
          code: z.string(),
          message: z.string(),
          params: z.record(z.string(), z.unknown()).default({}),
        }),
      )
      .default([]),
    request_id: z.string().nullable().default(null),
  }),
});

// The generic code for an answer without an envelope, such as a proxy's error page.
const STATUS_CODES: Readonly<Record<number, string>> = {
  400: 'malformed_request',
  401: 'authentication_required',
  403: 'permission_denied',
  404: 'not_found',
  409: 'conflict',
  413: 'payload_too_large',
  422: 'validation_error',
  426: 'client_upgrade_required',
  429: 'rate_limited',
  503: 'service_unavailable',
};

function statusCode(status: number): string {
  return STATUS_CODES[status] ?? (status >= 500 ? 'internal_error' : 'unexpected_response');
}

function header(headers: unknown, name: string): string | null {
  const value = (headers as Record<string, unknown> | undefined)?.[name];
  return typeof value === 'string' ? value : null;
}

function seconds(value: string | null): number | null {
  const parsed = value === null ? NaN : Number(value);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}

/** Turns anything a request can throw into an `ApiError`. */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  if (isCancel(error)) return new ApiError({ kind: 'cancelled', code: 'cancelled' });
  if (!isAxiosError(error)) return new ApiError({ kind: 'unexpected', code: 'unexpected_error' });
  const response = error.response;
  if (!response) {
    const timedOut = error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT';
    return timedOut
      ? new ApiError({ kind: 'timeout', code: 'timeout' })
      : new ApiError({ kind: 'network', code: 'network_error' });
  }
  const parsed = envelopeSchema.safeParse(response.data);
  const body = parsed.success ? parsed.data.error : null;
  return new ApiError({
    kind: 'response',
    status: response.status,
    code: body?.code ?? statusCode(response.status),
    serverMessage: body?.message ?? null,
    details: body?.details ?? [],
    requestId: body?.request_id ?? header(response.headers, 'x-request-id'),
    retryAfterSeconds: seconds(header(response.headers, 'retry-after')),
  });
}
