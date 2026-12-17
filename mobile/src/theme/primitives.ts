/**
 * The raw palette (DESIGN_SYSTEM §3.1). The only place hex values live (D-007): semantic tokens map
 * onto these names, and nothing outside `src/theme/` reads them.
 *
 * The premium redesign's palette (D-114): cool slates, a vivid blue, and an indigo beside it. Where
 * a suggested colour missed its contrast target as text, the `…700` step carries the text and the
 * vivid `…500` step fills shapes: dots, bars, and chart marks.
 */
export const palette = {
  blue600: '#2563EB',
  blue500: '#3B82F6',
  blue400: '#60A5FA',
  blue50: '#EDF3FF',
  blueDeep: '#22374D',
  indigo600: '#4F46E5',
  indigo500: '#6366F1',
  indigo400: '#818CF8',
  indigo300: '#A5B4FC',
  indigo50: '#EDEEFE',
  indigoDeep: '#20244A',

  emerald700: '#047857',
  emerald500: '#10B981',
  emerald400: '#34D399',
  emerald50: '#E6F7F0',
  emeraldDeep: '#0D2B24',
  amber700: '#A84B08',
  amber500: '#F59E0B',
  amber400: '#FBBF24',
  amber50: '#FEF4E2',
  amberDeep: '#33260D',
  red700: '#C81E1E',
  red500: '#EF4444',
  red400: '#F87171',
  red50: '#FDECEC',
  redDeep: '#371A20',
  sky700: '#0369A1',
  sky500: '#0EA5E9',
  sky400: '#38BDF8',
  sky50: '#E5F3FC',
  skyDeep: '#0D2A3D',

  // Chart series beyond the blue (DESIGN_SYSTEM §3.5), each mode's own steps.
  amber600: '#CA7A12',
  teal600: '#0D9488',
  teal500: '#14A394',
  violet600: '#7C3AED',
  violet500: '#9163F2',
  pink600: '#DB2777',
  pink500: '#E64C93',
  lime700: '#4D7C0F',
  lime600: '#6B9E16',

  neutral0: '#FFFFFF',
  neutral25: '#F4F7FB',
  neutral50: '#EAF0F7',
  neutral100: '#DDE5EF',
  neutral400: '#94A3B8',
  neutral450: '#7B899E',
  neutral600: '#56647A',
  neutral700: '#4B5A70',
  neutral900: '#0F172A',

  ink950: '#080D17',
  ink900: '#111827',
  ink850: '#151E2F',
  ink800: '#1C2739',
  ink700: '#26334A',
  ink650: '#2B3951',
  ink500: '#667892',
  ink450: '#5B6B83',
  ink300: '#94A3B8',
  ink50: '#F8FAFC',

  scrimLight: 'rgba(15,23,42,0.42)',
  scrimDark: 'rgba(2,6,14,0.66)',
} as const;
