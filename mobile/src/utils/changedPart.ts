/**
 * The part of a record that a change made or changed, where the API answers with all of them, such
 * as a contract's milestones (D-130) or a project's members (D-135): the part is the one of that
 * id, or, when it was just added, the one that wasn't there before.
 */
export function changedPart<Part extends { id: string }>(
  parts: readonly Part[],
  before: readonly { id: string }[],
  id?: string,
): Part {
  const known = new Set(before.map((each) => each.id));
  const found = parts.find((each) => (id === undefined ? !known.has(each.id) : each.id === id));
  if (found === undefined) {
    throw new Error('The record came back without the part that was changed.');
  }
  return found;
}
