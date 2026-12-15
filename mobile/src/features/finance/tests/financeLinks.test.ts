import { MODULES } from '@/config/modules';

import { FINANCE_LINKS } from '../constants/financeLinks';

it('opens finance for every grant that one of its sections needs', () => {
  const entry = MODULES.find((module) => module.id === 'finance');
  const linked = new Set(FINANCE_LINKS.flatMap((link) => link.permissions));
  expect([...(entry?.entryPermissions ?? [])].sort()).toEqual([...linked].sort());
});
