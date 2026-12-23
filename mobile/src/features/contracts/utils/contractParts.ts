/**
 * The part of a contract that a change made or changed. A milestone's or a guarantee's change
 * answers with the whole contract (D-130): the part is the one of that id, or, when it was just
 * added, the one the contract didn't have before.
 */
export function changedPart<Part extends { id: string }>(
  parts: readonly Part[],
  before: readonly { id: string }[],
  id?: string,
): Part {
  const known = new Set(before.map((each) => each.id));
  const found = parts.find((each) => (id === undefined ? !known.has(each.id) : each.id === id));
  if (found === undefined) {
    throw new Error('The contract came back without the part that was changed.');
  }
  return found;
}
