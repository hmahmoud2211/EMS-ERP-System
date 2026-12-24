/** A stored decimal without the zeros that only fill its scale: "50.12500000" as "50.125". */
export function plainDecimal(text: string): string {
  return text.includes('.') ? text.replace(/0+$/, '').replace(/\.$/, '') : text;
}

export function isZeroDecimal(text: string): boolean {
  return /^-?0*(\.0*)?$/.test(text);
}

const DECIMAL = /^(-?)(\d+)(?:\.(\d+))?$/;

/** One decimal string less another, exactly: whole units of the finer of the two, never floats
 * (Rule §13). Null where either isn't a number, such as while it is typed. */
export function subtractDecimals(from: string, less: string): string | null {
  const [a, b] = [DECIMAL.exec(from), DECIMAL.exec(less)];
  if (!a || !b) return null;
  const scale = Math.max(a[3]?.length ?? 0, b[3]?.length ?? 0);
  const units = ([, sign = '', whole = '', part = '']: RegExpExecArray) =>
    BigInt(`${sign}${whole}${part.padEnd(scale, '0')}`);
  const difference = units(a) - units(b);
  const digits = String(difference < 0 ? -difference : difference).padStart(scale + 1, '0');
  const whole = digits.slice(0, digits.length - scale);
  const text = scale === 0 ? whole : plainDecimal(`${whole}.${digits.slice(-scale)}`);
  return difference < 0 ? `-${text}` : text;
}
