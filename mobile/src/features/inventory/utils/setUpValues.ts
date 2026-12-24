import { orNull } from '@/validation/fields';

import type { CategoryRead, ManufacturerRead, UnitRead } from '../api/catalogueApi';
import type { BinRead, WarehouseRead } from '../api/stockApi';
import type {
  BinValues,
  CategoryValues,
  ManufacturerValues,
  UnitValues,
  WarehouseValues,
} from '../schemas/setUpSchemas';

interface Named {
  code: string;
  name_en: string | null;
  name_ar: string | null;
}

const NOTHING = { code: '', name_en: '', name_ar: '' };
const namesOf = (entry: Named) => ({
  code: entry.code,
  name_en: entry.name_en ?? '',
  name_ar: entry.name_ar ?? '',
});
const sentNames = (values: typeof NOTHING) => ({
  code: values.code,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

export const EMPTY_CATEGORY: CategoryValues = { ...NOTHING, parent_id: null };
export const toCategoryValues = (category: CategoryRead): CategoryValues => ({
  ...namesOf(category),
  parent_id: category.parent_id,
});
export const toCategoryBody = (values: CategoryValues) => ({
  ...sentNames(values),
  parent_id: values.parent_id,
});

export const EMPTY_MANUFACTURER: ManufacturerValues = { ...NOTHING, country_code: '', website: '' };
export const toManufacturerValues = (manufacturer: ManufacturerRead): ManufacturerValues => ({
  ...namesOf(manufacturer),
  country_code: manufacturer.country_code ?? '',
  website: manufacturer.website ?? '',
});
export const toManufacturerBody = (values: ManufacturerValues) => ({
  ...sentNames(values),
  country_code: orNull(values.country_code)?.toUpperCase() ?? null,
  website: orNull(values.website),
});

export const EMPTY_UNIT: UnitValues = { ...NOTHING, decimal_places: '0' };
export const toUnitValues = (unit: UnitRead): UnitValues => ({
  ...namesOf(unit),
  decimal_places: String(unit.decimal_places),
});
/** An existing unit keeps its decimal places: another number of them is another unit. */
export const toUnitBody = (values: UnitValues) => ({
  names: sentNames(values),
  decimal_places: Number(values.decimal_places),
});
export type UnitBody = ReturnType<typeof toUnitBody>;

export const EMPTY_WAREHOUSE: WarehouseValues = { ...NOTHING, branch_id: null, address: '' };
export const toWarehouseValues = (warehouse: WarehouseRead): WarehouseValues => ({
  ...namesOf(warehouse),
  branch_id: warehouse.branch.id,
  address: warehouse.address ?? '',
});
/** A warehouse stays in its branch: its stock and its history are that branch's. */
export const toWarehouseBody = (values: WarehouseValues) => ({
  changes: { ...sentNames(values), address: orNull(values.address) },
  branch_id: values.branch_id ?? '',
});
export type WarehouseBody = ReturnType<typeof toWarehouseBody>;

export const EMPTY_BIN: BinValues = { ...NOTHING, holds_damaged: false };
export const toBinValues = (bin: BinRead): BinValues => ({
  ...namesOf(bin),
  holds_damaged: bin.holds_damaged,
});
export const toBinBody = (values: BinValues) => ({
  names: sentNames(values),
  holds_damaged: values.holds_damaged,
});
export type BinBody = ReturnType<typeof toBinBody>;
