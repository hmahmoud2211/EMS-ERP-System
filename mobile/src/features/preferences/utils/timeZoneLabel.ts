/** An IANA name as people read it: "America/New_York" becomes "America/New York". */
export function timeZoneLabel(zone: string): string {
  return zone.replaceAll('_', ' ');
}

/** The zones whose name contains the search, ignoring case, spaces, and underscores. */
export function filterTimeZones(zones: readonly string[], search: string): string[] {
  const needle = normalize(search);
  return needle ? zones.filter((zone) => normalize(zone).includes(needle)) : [...zones];
}

function normalize(text: string): string {
  return text.trim().toLowerCase().replaceAll('_', ' ');
}
