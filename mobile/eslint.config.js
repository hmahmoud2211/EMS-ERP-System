// ESLint flat config: Expo's rules, Prettier for formatting, and the project's rules (D-076, D-077).
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');
const prettierConfig = require('eslint-config-prettier/flat');

const FEATURE_INDEX_ONLY = {
  group: ['@/features/*/*'],
  message: 'Import another feature only through its index.ts (Rule §6).',
};
const NETWORK_MESSAGE = 'Use the feature API service through a query hook (Rule §8).';
const TOKEN_MESSAGE =
  'Use a theme token (useTheme or createStyles): raw values live only in src/theme (D-007).';

// Style properties whose numbers must come from tokens: spacing, sizes, radii, type (Rule §17).
const SIZED = [
  'margin',
  'marginTop',
  'marginBottom',
  'marginStart',
  'marginEnd',
  'marginHorizontal',
  'marginVertical',
  'padding',
  'paddingTop',
  'paddingBottom',
  'paddingStart',
  'paddingEnd',
  'paddingHorizontal',
  'paddingVertical',
  'gap',
  'rowGap',
  'columnGap',
  'top',
  'bottom',
  'start',
  'end',
  'width',
  'height',
  'minWidth',
  'minHeight',
  'maxWidth',
  'maxHeight',
  'borderRadius',
  'borderWidth',
  'fontSize',
  'lineHeight',
  'letterSpacing',
].join('|');
// Physical sides don't flip in RTL; the logical start/end ones do (DESIGN_SYSTEM §7).
const PHYSICAL = [
  'left',
  'right',
  'marginLeft',
  'marginRight',
  'paddingLeft',
  'paddingRight',
  'borderLeftWidth',
  'borderRightWidth',
  'borderLeftColor',
  'borderRightColor',
  'borderTopLeftRadius',
  'borderTopRightRadius',
  'borderBottomLeftRadius',
  'borderBottomRightRadius',
].join('|');

// Props that people read or hear: they take translated text only.
const TEXT_PROPS = [
  'accessibilityLabel',
  'accessibilityHint',
  'placeholder',
  'title',
  'label',
].join('|');

const DESIGN_RULES = [
  {
    selector: 'Literal[value=/^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/]',
    message: TOKEN_MESSAGE,
  },
  { selector: 'Literal[value=/^(?:rgb|rgba|hsl|hsla)\\(/]', message: TOKEN_MESSAGE },
  {
    // Named colours ('red'); hex and rgb() strings are caught by the two rules above.
    selector:
      "Property[key.name=/[cC]olor$/] > Literal:not([value='transparent']):not([value=/^(?:#|rgb|hsl)/])",
    message: TOKEN_MESSAGE,
  },
  { selector: `Property[key.name=/^(?:${SIZED})$/] > Literal[value>0]`, message: TOKEN_MESSAGE },
  {
    selector: `Property[key.name=/^(?:${PHYSICAL})$/]`,
    message:
      'Use start/end instead of left/right, so the layout mirrors in RTL (DESIGN_SYSTEM §7).',
  },
  {
    selector: "Property[key.name='textAlign'] > Literal[value=/^(?:left|right)$/]",
    message: "Use textAlign 'auto' (or start-relative layout), so text follows the language.",
  },
  {
    selector: 'JSXText[value=/[A-Za-z\\u0600-\\u06FF]/]',
    message: "Use a translation key, t('module.key'): no hardcoded text (Rule §18).",
  },
  {
    selector: `JSXAttribute[name.name=/^(?:${TEXT_PROPS})$/] > Literal`,
    message: "Use a translation key, t('module.key'): no hardcoded text (Rule §18).",
  },
  {
    selector: `JSXAttribute[name.name=/^(?:${TEXT_PROPS})$/] > JSXExpressionContainer > :matches(Literal, TemplateLiteral)`,
    message: "Use a translation key, t('module.key'): no hardcoded text (Rule §18).",
  },
  {
    selector: "JSXAttribute[name.name='style'] ObjectExpression",
    message: 'Move styles into createStyles; inline style objects are not allowed (Rule §5).',
  },
];

module.exports = defineConfig([
  expoConfig,
  prettierConfig,
  {
    ignores: [
      'node_modules/',
      '.expo/',
      'dist/',
      'coverage/',
      'ios/',
      'android/',
      'src/api/generated/',
    ],
  },
  {
    // A promise nobody awaits hides its failure, and in tests it overlaps act() (D-080).
    files: ['**/*.{ts,tsx}'],
    languageOptions: { parserOptions: { projectService: true } },
    rules: { '@typescript-eslint/no-floating-promises': 'error' },
  },
  {
    rules: {
      'import/no-cycle': 'error',
      'no-restricted-imports': ['error', { patterns: [FEATURE_INDEX_ONLY] }],
    },
  },
  {
    files: ['app/**/*.{ts,tsx}', 'src/**/*.{ts,tsx}'],
    ignores: ['src/theme/**', '**/tests/**', '**/*.test.{ts,tsx}'],
    rules: { 'no-restricted-syntax': ['error', ...DESIGN_RULES] },
  },
  {
    // Screens, components, and route files never call the network directly (Rule §8).
    files: [
      'app/**/*.tsx',
      'src/components/**/*.tsx',
      'src/features/*/screens/**/*.tsx',
      'src/features/*/components/**/*.tsx',
    ],
    rules: {
      'no-restricted-imports': [
        'error',
        { paths: [{ name: 'axios', message: NETWORK_MESSAGE }], patterns: [FEATURE_INDEX_ONLY] },
      ],
      'no-restricted-globals': ['error', { name: 'fetch', message: NETWORK_MESSAGE }],
    },
  },
]);
