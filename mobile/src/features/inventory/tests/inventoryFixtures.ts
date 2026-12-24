import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { CategoryRead, ManufacturerRead, ProductRead, UnitRead } from '../api/catalogueApi';

// A synthetic catalogue of a synthetic company (Rule §25).
const STAMPS = { created_at: '2026-12-20T08:00:00Z', updated_at: '2026-12-20T08:00:00Z' };
const ENTRY = { status: 'active' as const, version: 1, ...STAMPS };
const MODULES = ['inventory'];

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const added = (data: unknown): MockAnswer => ({ status: 201, data });

export const MANAGER = {
  'inventory.view': 'organization',
  'inventory.products.manage': 'organization',
};
export const READER = { 'inventory.view': 'branch' };

export const reader = (permissions: Record<string, string>): MockAnswer =>
  ok(
    syntheticBootstrap({
      permissions,
      modules: MODULES,
      feature_flags: { 'module.inventory': true },
    }),
  );

const category = (
  id: string,
  name: string,
  parent: string | null = null,
  status: 'active' | 'inactive' = 'active',
): CategoryRead => ({
  ...ENTRY,
  id,
  code: id.slice(2).toUpperCase(),
  name_en: name,
  name_ar: null,
  parent_id: parent,
  status,
});
export const SENSORS = category('c-sensor', 'Sensors');
export const PRESSURE = category('c-pressure', 'Pressure transmitters', SENSORS.id);
export const PANELS = category('c-panel', 'Control panels', null, 'inactive');

export const MAKER: ManufacturerRead = {
  ...ENTRY,
  id: 'm-1',
  code: 'SYN',
  name_en: 'Synthetic Instruments',
  name_ar: 'أجهزة تجريبية',
  country_code: 'EG',
  website: 'instruments.example',
};
export const PIECE: UnitRead = {
  ...ENTRY,
  id: 'u-piece',
  code: 'PCS',
  name_en: 'Piece',
  name_ar: 'قطعة',
  decimal_places: 0,
};
export const METRE: UnitRead = {
  ...ENTRY,
  id: 'u-metre',
  code: 'M',
  name_en: 'Metre',
  name_ar: 'متر',
  decimal_places: 2,
};

export const BARCODE = '6221234567890';
export const product = (overrides: Partial<ProductRead> = {}): ProductRead => ({
  ...ENTRY,
  id: 'p-1',
  number: 'PRD-00001',
  kind: 'equipment',
  name_en: 'Pressure transmitter',
  name_ar: 'جهاز إرسال ضغط',
  category: PRESSURE,
  unit: PIECE,
  manufacturer: MAKER,
  brand: null,
  model_number: 'PT-100',
  part_number: 'SYN-100',
  barcode: BARCODE,
  tracking: 'serial',
  version: 4,
  description: 'Synthetic product.',
  specifications: [
    {
      id: 's-1',
      label_en: 'Range',
      label_ar: null,
      text_value: null,
      number_value: '16.000000',
      yes_no_value: null,
      number_unit: 'bar',
    },
    {
      id: 's-2',
      label_en: 'Explosion-proof',
      label_ar: null,
      text_value: null,
      number_value: null,
      yes_no_value: false,
      number_unit: null,
    },
  ],
  can_manage: true,
  ...overrides,
});

/** What the module's screens usually read. */
export const INVENTORY_ROUTES: Record<string, MockAnswer> = {
  'get /products': page([product()]),
  'get /products/p-1': ok(product()),
  'get /product-categories': page([SENSORS, PRESSURE, PANELS]),
  'get /product-categories/c-pressure': ok(PRESSURE),
  'get /product-categories/c-sensor': ok(SENSORS),
  'get /manufacturers': page([MAKER]),
  'get /manufacturers/m-1': ok(MAKER),
  'get /units-of-measure': page([PIECE, METRE]),
  'get /units-of-measure/u-metre': ok(METRE),
};
