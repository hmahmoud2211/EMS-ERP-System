import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['inventory.view'];
const MANAGE = ['inventory.products.manage'];

/** What is in stock and what happens to it, the catalogue, then how both are set up. */
export const INVENTORY_LINKS: readonly HubLink[] = [
  {
    key: 'stock',
    group: 'inventory.hub.stock',
    title: 'inventory.stock.title',
    route: ROUTES.stock,
    icon: 'cube-outline',
    permissions: VIEW,
  },
  {
    key: 'operations',
    group: 'inventory.hub.stock',
    title: 'inventory.operations.title',
    route: ROUTES.stockOperations,
    icon: 'swap-horizontal',
    permissions: VIEW,
  },
  {
    key: 'counts',
    group: 'inventory.hub.stock',
    title: 'inventory.counts.title',
    route: ROUTES.stockCounts,
    icon: 'clipboard-check-outline',
    permissions: VIEW,
  },
  {
    key: 'adjustments',
    group: 'inventory.hub.stock',
    title: 'inventory.adjustments.title',
    route: ROUTES.stockAdjustments,
    icon: 'plus-minus-variant',
    permissions: VIEW,
  },
  {
    key: 'reservations',
    group: 'inventory.hub.stock',
    title: 'inventory.reservations.title',
    route: ROUTES.stockReservations,
    icon: 'lock-outline',
    permissions: VIEW,
  },
  {
    key: 'serials',
    group: 'inventory.hub.stock',
    title: 'inventory.serials.title',
    route: ROUTES.serialNumbers,
    icon: 'numeric',
    permissions: VIEW,
  },
  {
    key: 'moves',
    group: 'inventory.hub.stock',
    title: 'inventory.moves.title',
    route: ROUTES.stockMoves,
    icon: 'history',
    permissions: VIEW,
  },
  {
    key: 'products',
    group: 'inventory.hub.catalogue',
    title: 'inventory.products.title',
    route: ROUTES.products,
    icon: 'package-variant-closed',
    permissions: VIEW,
  },
  {
    key: 'scan',
    group: 'inventory.hub.catalogue',
    title: 'inventory.scan.title',
    route: ROUTES.scanProduct,
    icon: 'barcode-scan',
    permissions: VIEW,
  },
  {
    key: 'warehouses',
    group: 'inventory.hub.setUp',
    title: 'inventory.warehouses.title',
    route: ROUTES.warehouses,
    icon: 'warehouse',
    permissions: VIEW,
  },
  {
    key: 'categories',
    group: 'inventory.hub.setUp',
    title: 'inventory.categories.title',
    route: ROUTES.productCategories,
    icon: 'file-tree-outline',
    permissions: MANAGE,
  },
  {
    key: 'manufacturers',
    group: 'inventory.hub.setUp',
    title: 'inventory.manufacturers.title',
    route: ROUTES.manufacturers,
    icon: 'factory',
    permissions: MANAGE,
  },
  {
    key: 'units',
    group: 'inventory.hub.setUp',
    title: 'inventory.units.title',
    route: ROUTES.units,
    icon: 'ruler',
    permissions: MANAGE,
  },
];
