import { ApiError, isApiError } from '@/api';

/**
 * An API error with its fields renamed, for a form whose fields aren't the body's own, such as one
 * step of a list that is sent whole: `steps.2.sla_hours` becomes `sla_hours`.
 */
export function renameApiFields(error: unknown, rename: (field: string) => string): unknown {
  if (!isApiError(error)) return error;
  const { kind, code, status, serverMessage, requestId, retryAfterSeconds } = error;
  return new ApiError({
    kind,
    code,
    status,
    serverMessage,
    requestId,
    retryAfterSeconds,
    details: error.details.map((detail) => ({ ...detail, field: rename(detail.field) })),
  });
}
