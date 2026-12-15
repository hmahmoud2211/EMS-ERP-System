import type { FieldValues, Path, UseFormSetError } from 'react-hook-form';

import { isApiError } from '@/api';

/**
 * Puts the API's field errors (`details`, API_CONVENTIONS §7) on the form's fields. Returns
 * whether any matched, so the caller shows the rest as a form-level error.
 */
export function applyApiFieldErrors<Values extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<Values>,
  fields: readonly Path<Values>[],
): boolean {
  if (!isApiError(error)) return false;
  let applied = false;
  for (const detail of error.details) {
    const field = fields.find((name) => name === detail.field);
    if (field === undefined) continue;
    setError(field, { type: 'server', message: detail.message }, { shouldFocus: !applied });
    applied = true;
  }
  return applied;
}
