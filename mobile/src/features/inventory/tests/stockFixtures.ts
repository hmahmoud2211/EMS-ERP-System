import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { ProductRead } from '../api/catalogueApi';
import type {
  AdjustmentRead,
  CountLine,
  CountRead,
  ReorderRuleRead,
  ReservationRead,
} from '../api/stockControlApi';
import type {
  BinRead,
  MoveListItem,
  OperationRead,
  ProductStock,
  SerialRead,
  StockOnHand,
  StockPlace,
  WarehouseRead,
} from '../api/stockApi';
import { MANAGER, METRE, ok, PIECE, product } from './inventoryFixtures';

// Synthetic stock of a synthetic company (Rule §25).
export const AT = '2026-12-22T08:00:00Z';
const ENTRY = { status: 'active' as const, version: 1, created_at: AT, updated_at: AT };
export const ME = {
  id: '00000000-0000-4000-8000-0000000000aa',
  email: 'test.user@ems-demo.example',
  display_name: 'Test User (synthetic)',
};
export const KEEPER = { id: 'user-2', email: 'keeper@example.test', display_name: 'Sami Keeper' };

/** Everything that the module's stock lets somebody do. */
export const STOCK_MANAGER = {
  ...MANAGER,
  'inventory.warehouses.manage': 'organization',
  'inventory.moves.create': 'organization',
  'inventory.valuation.view': 'organization',
  'inventory.reservations.manage': 'organization',
  'inventory.counts.manage': 'organization',
  'inventory.adjustments.approve': 'organization',
};

export const STORE: WarehouseRead = {
  ...ENTRY,
  id: 'w-1',
  code: 'WH1',
  name_en: 'Main Store',
  name_ar: 'المستودع الرئيسي',
  branch: { id: 'b-1', code: 'HQ', name_en: 'Head Office', name_ar: null },
  address: null,
};
export const DEPOT: WarehouseRead = { ...STORE, id: 'w-2', code: 'WH2', name_en: 'Depot' };
const place = (id: string, code: string, warehouse = STORE, damaged = false): StockPlace => ({
  id,
  code,
  name_en: `Bin ${code}`,
  name_ar: null,
  holds_damaged: damaged,
  warehouse: {
    id: warehouse.id,
    code: warehouse.code,
    name_en: warehouse.name_en,
    name_ar: warehouse.name_ar,
  },
});
export const A1 = place('l-a1', 'A1');
export const D1 = place('l-d1', 'D1', DEPOT);
export const BROKEN = place('l-dmg', 'DMG', STORE, true);
export const bin = (at: StockPlace): BinRead => ({ ...ENTRY, ...at });

export const TRANSMITTER = product();
export const CABLE: ProductRead = product({
  id: 'p-cable',
  number: 'PRD-00002',
  kind: 'consumable',
  name_en: 'Signal cable',
  name_ar: 'كابل إشارة',
  unit: METRE,
  tracking: 'none',
  barcode: 'CABLE-1',
});
export const GREASE: ProductRead = product({
  id: 'p-grease',
  number: 'PRD-00003',
  kind: 'consumable',
  name_en: 'Grease',
  name_ar: null,
  unit: PIECE,
  tracking: 'lot',
  barcode: 'GREASE-1',
});
const stocked = ({ id, number, kind, name_en, name_ar, unit }: ProductRead) => ({
  id,
  number,
  kind,
  name_en,
  name_ar,
  unit,
});

export const held = (
  id: string,
  of: ProductRead,
  quantity: string,
  overrides: Partial<StockOnHand> = {},
): StockOnHand => ({
  id,
  product: stocked(of),
  lot: null,
  serial: null,
  quantity,
  location: A1,
  reserved_quantity: '0',
  updated_at: AT,
  ...overrides,
});
export const CABLE_HELD = held('q-cable', CABLE, '120.5', { reserved_quantity: '20.5' });
export const SERIAL = { id: 'sn-1', number: 'SYN-0001' };
export const TRANSMITTER_HELD = held('q-pt', TRANSMITTER, '1', { serial: SERIAL });

export const move = (overrides: Partial<MoveListItem> = {}): MoveListItem => ({
  id: 'm-1',
  product: stocked(CABLE),
  lot: null,
  serial: null,
  quantity: '30',
  operation_id: 'op-1',
  operation_number: 'ISS-2026-00001',
  kind: 'issue',
  from_location: A1,
  to_location: null,
  returned_move_id: null,
  reservation_id: null,
  created_at: AT,
  ...overrides,
});
const EGP = (amount: string) => ({ amount, currency: 'EGP' });
export const issue = (overrides: Partial<OperationRead> = {}): OperationRead => ({
  id: 'op-1',
  number: 'ISS-2026-00001',
  kind: 'issue',
  warehouse: A1.warehouse,
  to_warehouse: null,
  note: 'For the synthetic job',
  adjustment_id: null,
  source: null,
  created_by: ME,
  created_at: AT,
  moves: [
    {
      ...move(),
      returned_quantity: '10',
      unit_cost: EGP('12.5000'),
      value: EGP('375.00'),
      cost_variance: EGP('0.00'),
    },
  ],
  ...overrides,
});

export const reservation = (overrides: Partial<ReservationRead> = {}): ReservationRead => ({
  id: 'r-1',
  product: stocked(CABLE),
  lot: null,
  serial: null,
  location: A1,
  quantity: '20.5',
  issued_quantity: '5',
  status: 'active',
  source: null,
  note: 'Pump station, Sunday',
  created_by: ME,
  version: 3,
  created_at: AT,
  ...overrides,
});

export const adjustment = (overrides: Partial<AdjustmentRead> = {}): AdjustmentRead => ({
  id: 'a-1',
  number: 'ADJ-2026-00001',
  warehouse: A1.warehouse,
  reason: 'damage',
  note: 'Crushed in the rack',
  count_id: null,
  status: 'pending',
  requested_by: KEEPER,
  decided_by: null,
  decided_at: null,
  decision_note: null,
  version: 2,
  created_at: AT,
  operation_id: null,
  lines: [
    {
      id: 'al-1',
      product: stocked(CABLE),
      location: A1,
      lot_number: null,
      serial_number: null,
      quantity: '-4',
      unit_cost: null,
    },
  ],
  ...overrides,
});

export const count = (overrides: Partial<CountRead> = {}): CountRead => ({
  id: 'c-1',
  number: 'CNT-2026-00001',
  warehouse: A1.warehouse,
  status: 'open',
  note: null,
  created_by: ME,
  created_at: AT,
  completed_at: null,
  version: 1,
  line_count: 2,
  counted_line_count: 0,
  adjustment: null,
  ...overrides,
});
export const countLine = (
  id: string,
  of: ProductRead,
  overrides: Partial<CountLine> = {},
): CountLine => ({
  id,
  product: { ...stocked(of), barcode: of.barcode, tracking: of.tracking },
  location: A1,
  lot_number: null,
  serial_number: null,
  counted_quantity: null,
  counted_at: null,
  expected_quantity: null,
  ...overrides,
});
export const CABLE_LINE = countLine('cl-1', CABLE);
export const TRANSMITTER_LINE = countLine('cl-2', TRANSMITTER, { serial_number: SERIAL.number });

export const productStock: ProductStock = {
  quantity: '120.5',
  reserved_quantity: '20.5',
  damaged_quantity: '0',
  available_quantity: '100',
  unit: METRE,
  warehouses: [
    {
      warehouse: A1.warehouse,
      quantity: '120.5',
      reserved_quantity: '20.5',
      damaged_quantity: '0',
      available_quantity: '100',
    },
  ],
  average_cost: EGP('12.5000'),
};
export const serial = (overrides: Partial<SerialRead> = {}): SerialRead => ({
  ...SERIAL,
  product: stocked(TRANSMITTER),
  status: 'in_stock',
  location: A1,
  created_at: AT,
  ...overrides,
});

export const reorderRule = (overrides: Partial<ReorderRuleRead> = {}): ReorderRuleRead => ({
  id: 'rr-1',
  product: stocked(CABLE),
  warehouse: A1.warehouse,
  minimum_quantity: '20.0000',
  reorder_point: '50.0000',
  reorder_quantity: '200.0000',
  available_quantity: '40',
  is_due: true,
  below_minimum: false,
  version: 3,
  created_at: AT,
  updated_at: AT,
  ...overrides,
});

/** What the stock's screens usually read. */
export const STOCK_ROUTES: Record<string, MockAnswer> = {
  'get /products': page([TRANSMITTER, CABLE, GREASE]),
  'get /warehouses': page([STORE, DEPOT]),
  'get /warehouses/w-1': ok(STORE),
  'get /storage-locations': page([bin(A1), bin(BROKEN)]),
  'get /stock': page([CABLE_HELD, TRANSMITTER_HELD]),
  'get /stock-operations': page([issue()]),
  'get /stock-operations/op-1': ok(issue()),
  'get /stock-moves': page([move()]),
  'get /serial-numbers': page([serial()]),
  'get /serial-numbers/sn-1': ok(serial()),
  'get /stock-reservations': page([reservation()]),
  'get /stock-reservations/r-1': ok(reservation()),
  'get /stock-adjustments': page([adjustment()]),
  'get /stock-adjustments/a-1': ok(adjustment()),
  'get /inventory-counts': page([count()]),
  'get /inventory-counts/c-1': ok(count()),
  'get /inventory-counts/c-1/lines': page([CABLE_LINE, TRANSMITTER_LINE]),
  'get /reorder-rules': page([reorderRule()]),
  'get /reorder-rules/rr-1': ok(reorderRule()),
  'get /reorder-rules/due': page([reorderRule()]),
  'get /branches': page([STORE.branch]),
};
