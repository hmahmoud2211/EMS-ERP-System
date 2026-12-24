import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['procurement.view'];

/** What is being purchased, then the suppliers with what is known about them. */
export const PROCUREMENT_LINKS: readonly HubLink[] = [
  {
    key: 'requests',
    group: 'procurement.hub.buying',
    title: 'procurement.requests.title',
    route: ROUTES.purchaseRequests,
    icon: 'cart-outline',
    permissions: VIEW,
  },
  {
    key: 'rfqs',
    group: 'procurement.hub.buying',
    title: 'procurement.rfqs.title',
    route: ROUTES.rfqs,
    icon: 'email-outline',
    permissions: VIEW,
  },
  {
    key: 'suppliers',
    group: 'procurement.hub.suppliers',
    title: 'procurement.suppliers.title',
    route: ROUTES.suppliers,
    icon: 'truck-outline',
    permissions: VIEW,
  },
  {
    key: 'prices',
    group: 'procurement.hub.suppliers',
    title: 'procurement.prices.title',
    route: ROUTES.supplierPrices,
    icon: 'tag-outline',
    permissions: ['procurement.prices.view'],
  },
  {
    key: 'bank-accounts',
    group: 'procurement.hub.suppliers',
    title: 'procurement.bank.title',
    route: ROUTES.supplierBankAccounts,
    icon: 'bank-outline',
    permissions: ['procurement.bank_details.manage'],
  },
  {
    key: 'categories',
    group: 'procurement.hub.suppliers',
    title: 'procurement.categories.title',
    route: ROUTES.supplierCategories,
    icon: 'shape-outline',
    permissions: ['procurement.suppliers.manage'],
  },
];
