/**
 * The message of a compound field's error, such as an amount with its currency: the error on
 * the whole value, or else the first one on its parts (`budget.amount`), as React Hook Form
 * nests them.
 */
export function nestedErrorMessage(error: unknown): string | undefined {
  if (typeof error !== 'object' || error === null) return undefined;
  const { message } = error as { message?: unknown };
  if (typeof message === 'string' && message !== '') return message;
  for (const [key, part] of Object.entries(error)) {
    if (key === 'ref') continue; // The control itself, not an error.
    const found = nestedErrorMessage(part);
    if (found !== undefined) return found;
  }
  return undefined;
}
