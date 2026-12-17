// Jest with jest-expo and React Native Testing Library (D-038). `@/` maps to `src/`, as in tsconfig.
/** @type {import('jest').Config} */
module.exports = {
  preset: 'jest-expo',
  // Reanimated's worklets run on the UI thread of a device; its resolver picks the JS ones.
  resolver: 'react-native-worklets/jest/resolver',
  setupFiles: ['react-native-gesture-handler/jestSetup', '<rootDir>/jest.setup.ts'],
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@tests/(.*)$': '<rootDir>/tests/$1',
  },
  testPathIgnorePatterns: ['/node_modules/', '/.expo/'],
  collectCoverageFrom: ['src/**/*.{ts,tsx}', '!src/api/generated/**'],
};
