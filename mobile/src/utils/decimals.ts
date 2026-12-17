/** A stored decimal without the zeros that only fill its scale: "50.12500000" as "50.125". */
export function plainDecimal(text: string): string {
  return text.includes('.') ? text.replace(/0+$/, '').replace(/\.$/, '') : text;
}

export function isZeroDecimal(text: string): boolean {
  return /^-?0*(\.0*)?$/.test(text);
}
