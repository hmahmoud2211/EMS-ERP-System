import { useHubSections } from '@/hooks/useHubSections';

import { SETTINGS_LINKS } from '../constants/settingsLinks';

/** The organization's settings the user may open, under their headings. */
export function useSettingsHubScreen() {
  return useHubSections(SETTINGS_LINKS);
}
