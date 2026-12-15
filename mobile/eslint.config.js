// ESLint flat config: Expo's rules, Prettier for formatting, and the project's boundaries (Rules §6, §8).
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');
const prettierConfig = require('eslint-config-prettier/flat');

// Screens, components, and route files never call the network directly (Rule §8).
const VIEW_FILES = [
  'app/**/*.tsx',
  'src/components/**/*.tsx',
  'src/features/*/screens/**/*.tsx',
  'src/features/*/components/**/*.tsx',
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
    rules: {
      'import/no-cycle': 'error',
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              group: ['@/features/*/*'],
              message: 'Import another feature only through its index.ts (Rule §6).',
            },
          ],
        },
      ],
    },
  },
  {
    files: VIEW_FILES,
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: [
            {
              name: 'axios',
              message: 'Use the feature API service through a query hook (Rule §8).',
            },
          ],
          patterns: [
            {
              group: ['@/features/*/*'],
              message: 'Import another feature only through its index.ts (Rule §6).',
            },
          ],
        },
      ],
      'no-restricted-globals': [
        'error',
        { name: 'fetch', message: 'Use the feature API service through a query hook (Rule §8).' },
      ],
    },
  },
]);
