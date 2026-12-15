/** Whether any of a record's texts contains the search term, for lists searched on the device. */
export function matchesTerm(term: string, texts: readonly (string | null | undefined)[]): boolean {
  const needle = term.trim().toLocaleLowerCase();
  return texts.some((text) => text?.toLocaleLowerCase().includes(needle));
}
