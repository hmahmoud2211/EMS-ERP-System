/** The serial numbers of a field that has one on each line. A number may have spaces inside. */
export function serialsIn(text: string): string[] {
  return text
    .split('\n')
    .map((number) => number.trim())
    .filter((number) => number !== '');
}

/** One more, such as one that was scanned, on a line of its own; one that is there stays once. */
export function withSerial(text: string, number: string): string {
  const numbers = serialsIn(text);
  return numbers.includes(number) ? text : [...numbers, number].join('\n');
}
