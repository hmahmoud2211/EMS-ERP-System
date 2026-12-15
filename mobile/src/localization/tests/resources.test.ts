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
});
