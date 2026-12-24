import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['inventory.view'];
const MANAGE = ['inventory.products.manage'];

/** What the module has, then how its catalogue is set up. */
export const INVENTORY_LINKS: readonly HubLink[] = [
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
