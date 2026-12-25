import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['procurement.view'];
const SEE_INVOICES = ['procurement.supplier_invoices.view'];

/** What is being purchased, what came, and what was billed, then the suppliers with what is known about them. */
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
    key: 'orders',
    group: 'procurement.hub.buying',
    title: 'procurement.orders.title',
    route: ROUTES.purchaseOrders,
    icon: 'clipboard-list-outline',
    permissions: VIEW,
  },
  {
    key: 'receipts',
    group: 'procurement.hub.goods',
    title: 'procurement.receipts.title',
    route: ROUTES.goodsReceipts,
    icon: 'package-variant-closed',
    permissions: VIEW,
  },
  {
    key: 'returns',
    group: 'procurement.hub.goods',
    title: 'procurement.returns.title',
    route: ROUTES.purchaseReturns,
    icon: 'undo-variant',
    permissions: VIEW,
  },
  {
    key: 'invoices',
    group: 'procurement.hub.bills',
    title: 'procurement.invoices.title',
    route: ROUTES.supplierInvoices,
    icon: 'file-document-outline',
    permissions: SEE_INVOICES,
  },
  {
    key: 'exceptions',
    group: 'procurement.hub.bills',
    title: 'procurement.invoices.exceptions',
    route: ROUTES.supplierInvoices,
    params: { status: 'exception' },
    icon: 'alert-circle-outline',
    permissions: ['procurement.match_exceptions.approve'],
  },
  {
    key: 'tolerances',
    group: 'procurement.hub.bills',
    title: 'procurement.tolerances.title',
    route: ROUTES.matchTolerances,
    icon: 'plus-minus-variant',
    permissions: SEE_INVOICES,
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
  {
    key: 'import',
    group: 'procurement.hub.suppliers',
    title: 'procurement.import.title',
    route: ROUTES.importSuppliers,
    icon: 'upload-outline',
    permissions: ['procurement.suppliers.manage'],
  },
];
