import { LANGUAGES, NAMESPACES } from '@/localization';

import { resources } from '../resources';

type Tree = { [key: string]: string | Tree };

function leaves(tree: Tree, prefix = ''): [string, string][] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'string' ? [[`${prefix}${key}`, value]] : leaves(value, `${prefix}${key}.`),
  );
}

const variables = (text: string) => [...text.matchAll(/{{\s*(\w+)\s*}}/g)].map((m) => m[1]).sort();

// Every key exists in both languages, with text, and with the same interpolation variables.
describe.each(NAMESPACES)('the %s namespace', (namespace) => {
  const [english, arabic] = LANGUAGES.map((language) =>
    Object.fromEntries(leaves(resources[language][namespace] as Tree)),
  ) as [Record<string, string>, Record<string, string>];

  it('has the same keys in Arabic and English', () => {
    expect(Object.keys(arabic).sort()).toEqual(Object.keys(english).sort());
  });

  it('has no empty text', () => {
    for (const text of [...Object.values(english), ...Object.values(arabic)]) {
      expect(text.trim()).not.toBe('');
    }
  });

  it('uses the same interpolation variables in both languages', () => {
    for (const [key, text] of Object.entries(english)) {
      expect([key, variables(arabic[key] ?? '')]).toEqual([key, variables(text)]);
    }
  });

  // Beside Arabic letters the parts of a date or of two numbers trade places: 2026-01-31 is read
  // as 31-01-2026, unless it is isolated (U+2066 to U+2069).
  it('keeps dates and pairs of numbers in their order in Arabic', () => {
    const open = Object.entries(arabic).filter(([, text]) =>
      /\d-\d+-\d|\d\.\d+, \d/.test(text.replace(/\u2066[^\u2069]*\u2069/g, '')),
    );
    expect(open).toEqual([]);
  });
});
