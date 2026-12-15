import { useContext } from 'react';

import { ThemeContext } from './ThemeContext';
import type { Theme } from './types';

export function useTheme(): Theme {
  const theme = useContext(ThemeContext);
  if (theme === null) throw new Error('useTheme must be used inside ThemeProvider');
  return theme;
}
