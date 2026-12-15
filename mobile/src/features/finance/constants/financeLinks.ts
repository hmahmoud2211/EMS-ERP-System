import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['finance.view'];
const ACCOUNTS = ['finance.accounts.view'];

/** The finance module's sections. The module opens for any of these grants (`config/modules`; a
 * test keeps the two in step). */
export const FINANCE_LINKS: readonly HubLink[] = [
  {
    key: 'entries',
    group: 'finance.hub.ledger',
    title: 'finance.entries.title',
    route: ROUTES.journalEntries,
    icon: 'book-check-outline',
    permissions: ['finance.journal_entries.view'],
  },
  {
    key: 'accounts',
    group: 'finance.hub.setUp',
    title: 'finance.accounts.title',
    route: ROUTES.accounts,
    icon: 'file-tree-outline',
    permissions: ACCOUNTS,
  },
  {
    key: 'roles',
    group: 'finance.hub.setUp',
    title: 'finance.roles.title',
    route: ROUTES.accountRoles,
    icon: 'link-variant',
    permissions: ACCOUNTS,
  },
  {
    key: 'journals',
    group: 'finance.hub.setUp',
    title: 'finance.journals.title',
    route: ROUTES.journals,
    icon: 'book-open-variant-outline',
    permissions: VIEW,
  },
  {
    key: 'periods',
    group: 'finance.hub.setUp',
    title: 'finance.years.title',
    route: ROUTES.fiscalYears,
    icon: 'calendar-month-outline',
    permissions: VIEW,
  },
  {
    key: 'rates',
    group: 'finance.hub.setUp',
    title: 'finance.rates.title',
    route: ROUTES.exchangeRates,
    icon: 'swap-horizontal',
    permissions: VIEW,
  },
  {
    key: 'settings',
    group: 'finance.hub.setUp',
    title: 'finance.settings.title',
    route: ROUTES.financeSettings,
    icon: 'cog-outline',
    permissions: VIEW,
  },
];
