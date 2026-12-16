import { ApiError, isApiError } from '@/api';

type Detail = ApiError['details'][number];

/**
 * An API error with its fields renamed, for a form whose fields aren't the body's own, such as one
 * step of a list that is sent whole: `steps.2.sla_hours` becomes `sla_hours`. `explain` may say
 * what is wrong in other words than the API's, which don't know what the field means.
 */
export function renameApiFields(
  error: unknown,
  rename: (field: string) => string,
  explain: (renamed: Detail) => string = ({ message }) => message,
): unknown {
  if (!isApiError(error)) return error;
  const { kind, code, status, serverMessage, requestId, retryAfterSeconds } = error;
  return new ApiError({
    kind,
    code,
    status,
    serverMessage,
    requestId,
    retryAfterSeconds,
    details: error.details.map((detail) => {
      const renamed = { ...detail, field: rename(detail.field) };
      return { ...renamed, message: explain(renamed) };
    }),
  });
}

/** Sends something, with the fields of its error renamed (`renameApiFields`) if it fails. */
export async function withRenamedFields<Result>(
  request: Promise<Result>,
  rename: (field: string) => string,
  explain?: (renamed: Detail) => string,
): Promise<Result> {
  try {
    return await request;
  } catch (error) {
    throw renameApiFields(error, rename, explain);
  }
}
