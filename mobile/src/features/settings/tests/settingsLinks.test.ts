import { MODULES } from '@/config/modules';

import { SETTINGS_LINKS } from '../hooks/useSettingsHubScreen';

it('opens the settings for every grant that one of them needs', () => {
  const entry = MODULES.find((module) => module.id === 'settings');
  const linked = new Set(SETTINGS_LINKS.flatMap((link) => link.permissions));
  expect([...(entry?.entryPermissions ?? [])].sort()).toEqual([...linked].sort());
});
