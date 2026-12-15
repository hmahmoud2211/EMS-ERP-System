/** The zones whose name contains the search, ignoring case, spaces, and underscores. */
export function filterTimeZones(zones: readonly string[], search: string): string[] {
  const needle = normalize(search);
  return needle ? zones.filter((zone) => normalize(zone).includes(needle)) : [...zones];
}

function normalize(text: string): string {
  return text.trim().toLowerCase().replaceAll('_', ' ');
}
