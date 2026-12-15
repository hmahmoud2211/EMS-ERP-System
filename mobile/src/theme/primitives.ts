/**
 * The raw palette (DESIGN_SYSTEM §3.1). The only place hex values live (D-007): semantic tokens map
 * onto these names, and nothing outside `src/theme/` reads them.
 *
 * Adjusted in P1-17 to meet their contrast targets: `green700` (was #15803D), `neutral450` and
 * `ink500` (input borders, 3:1 against every surface).
 */
export const palette = {
  blue700: '#174A8C',
  blue600: '#1E5AA8',
  blue300: '#6EA8F5',
  blue50: '#E6EEF9',
  navy700: '#16304F',
  teal700: '#0F766E',
  teal300: '#2DD4BF',
  green700: '#147A3A',
  amber700: '#B45309',
  red700: '#B91C1C',
  sky700: '#0369A1',
  violet600: '#7C3AED',
  violet300: '#A78BFA',
  pink700: '#BE185D',
  pink300: '#F472B6',
  lime700: '#4D7C0F',
  lime300: '#A3E635',
  sky300: '#38BDF8',
  green300: '#4ADE80',
  amber300: '#FBBF24',
  red300: '#F87171',

  neutral0: '#FFFFFF',
  neutral25: '#F5F7FA',
  neutral50: '#EEF2F6',
  neutral100: '#D9E0E8',
  neutral400: '#94A3B8',
  neutral450: '#788799',
  neutral500: '#64748B',
  neutral600: '#475569',
  neutral800: '#1E293B',
  neutral900: '#0F172A',

  ink950: '#0B1220',
  ink900: '#111A2B',
  ink850: '#172338',
  ink800: '#1C2A40',
  ink700: '#2A3A52',
  ink500: '#61789A',
  ink450: '#5F6F86',
  ink300: '#A9B6C8',
  ink100: '#E8EDF4',

  // Status tone backgrounds (DESIGN_SYSTEM §3.3).
  sky50: '#E6F2FA',
  green50: '#E8F5EC',
  amber50: '#FDF3E3',
  red50: '#FCEBEB',
  teal50: '#E3F4F2',
  skyDeep: '#0E2C40',
  greenDeep: '#12301F',
  amberDeep: '#3A2A0E',
  redDeep: '#3B1616',
  tealDeep: '#0F2E2B',

  scrimLight: 'rgba(15,23,42,0.48)',
  scrimDark: 'rgba(0,0,0,0.6)',
} as const;
