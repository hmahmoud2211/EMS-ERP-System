import { MODULES } from '@/config/modules';

import { PROCUREMENT_LINKS } from '../constants/procurementLinks';

it('opens the module for every grant that one of its links needs', () => {
  const entry = MODULES.find((module) => module.id === 'procurement');
  const opens = entry?.entryPermissions ?? [];
  // Prices, bank details, and categories come only with seeing suppliers.
  const alone = PROCUREMENT_LINKS.filter(({ group }) => group !== 'procurement.hub.suppliers');
  const linked = new Set(alone.flatMap((link) => link.permissions));
  linked.delete('procurement.match_exceptions.approve');
  expect([...linked].sort()).toEqual([...opens].sort());
});
