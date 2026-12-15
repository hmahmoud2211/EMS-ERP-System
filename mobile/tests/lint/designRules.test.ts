/**
 * @jest-environment node
 */
// The ESLint design rules (D-077): raw colours, raw sizes, physical sides, and inline styles are
// refused outside src/theme. The samples below are linted as if they were the named files.
import { ESLint } from 'eslint';

// The config object is passed in: Jest's sandbox can't run ESLint's dynamic import of the file.
// eslint-disable-next-line @typescript-eslint/no-require-imports
const config = require('../../eslint.config.js');
// Paths resolve from the working directory, mobile/, where Jest runs.
// The samples aren't files of the TypeScript project, so they are linted without types.
const UNTYPED = {
  files: ['**/*.{ts,tsx}'],
  languageOptions: { parserOptions: { projectService: false } },
  rules: { '@typescript-eslint/no-floating-promises': 'off' },
};
const eslint = new ESLint({
  overrideConfigFile: true,
  overrideConfig: [...config, UNTYPED],
});
const SCREEN = 'src/features/sample/screens/SampleScreen.tsx';

async function refusals(code: string, filePath = SCREEN): Promise<string[]> {
  const [result] = await eslint.lintText(code, { filePath });
  const fatal = result?.messages.find((message) => message.fatal);
  // A sample that can't be parsed would refuse nothing, and pass for the wrong reason.
  if (fatal) throw new Error(fatal.message);
  return (result?.messages ?? [])
    .filter((message) => message.ruleId === 'no-restricted-syntax')
    .map((message) => message.message);
}

const styles = (body: string) => `
import { StyleSheet } from 'react-native';
export const styles = StyleSheet.create({ box: { ${body} } });
`;

describe('the design lint rules', () => {
  it.each([
    ["color: '#FFFFFF'", 'theme token'],
    ["backgroundColor: 'rgba(0,0,0,0.5)'", 'theme token'],
    ["color: 'red'", 'theme token'],
    ['padding: 12', 'theme token'],
    ['fontSize: 14', 'theme token'],
    ['marginLeft: 0', 'start/end'],
    ['right: 0', 'start/end'],
    ["textAlign: 'left'", "textAlign 'auto'"],
  ])('refuses %s in a screen', async (body, expected) => {
    const messages = await refusals(styles(body));
    expect(messages).toHaveLength(1);
    expect(messages[0]).toContain(expected);
  });

  it('refuses inline style objects', async () => {
    const code = `import { View } from 'react-native';
export function SampleScreen() { return <View style={{ flex: 1 }} />; }`;
    expect(await refusals(code)).toEqual([expect.stringContaining('createStyles')]);
  });

  it.each([
    'flex: 1',
    'padding: 0',
    "width: '100%'",
    "backgroundColor: 'transparent'",
    "alignItems: 'center'",
    'marginStart: 0',
  ])('allows %s', async (body) => {
    expect(await refusals(styles(body))).toEqual([]);
  });

  it.each([
    ['<Text>Submit</Text>', 'text'],
    ['<Text>إرسال</Text>', 'Arabic text'],
    ['<Text accessibilityLabel="Close" />', 'a literal label'],
    ["<TextInput placeholder={'Search'} />", 'a literal placeholder'],
    ['<Button title={`Save`} />', 'a template title'],
  ])('refuses %s (%s)', async (jsx) => {
    const code = `export function SampleScreen() { return ${jsx}; }`;
    expect(await refusals(code)).toEqual([expect.stringContaining('translation key')]);
  });

  it('allows translated text, values, and punctuation', async () => {
    const code = `export function SampleScreen({ t, name }) {
  return <Text accessibilityLabel={t('common:app.loading')}>{name} — {t('app.loading')}</Text>;
}`;
    expect(await refusals(code)).toEqual([]);
  });

  it('allows raw values in the theme folder and in tests', async () => {
    const code = "export const palette = { white: '#FFFFFF', gutter: 16 };";
    expect(await refusals(code, 'src/theme/primitives.ts')).toEqual([]);
    expect(await refusals(styles("color: '#FFFFFF'"), 'src/theme/tests/x.test.ts')).toEqual([]);
  });

  it('applies to route files and shared components too', async () => {
    for (const file of ['app/sample.tsx', 'src/components/AppSample.tsx']) {
      expect(await refusals(styles("color: '#FFFFFF'"), file)).toHaveLength(1);
    }
  });
});
