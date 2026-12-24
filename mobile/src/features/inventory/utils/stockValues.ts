import { normalDecimal } from '@/components';
import { orNull } from '@/validation/fields';

import type { ReservationRead } from '../api/stockControlApi';
import type { StockIssue, StockOnHand, StockReceipt, StockTransfer } from '../api/stockApi';
import { ASKED_REASONS } from '../constants/stock';
import type { LineProduct, StockLineValues, StockValues } from '../schemas/stockSchema';
import { serialsIn } from './serials';

export const emptyLine = (way: StockLineValues['way']): StockLineValues => ({
  way,
  stock_id: null,
  free: null,
  product_id: null,
  product: null,
  location_id: null,
  location_name: '',
  to_location_id: null,
  to_location_name: '',
  quantity: '',
  lot_number: '',
  serial_numbers: '',
  expires_on: null,
  unit_cost: '',
  reservation_id: null,
});

export const emptyStock = (way: StockLineValues['way']): StockValues => ({
  warehouse_id: null,
  to_warehouse_id: null,
  reason: null,
  note: '',
  lines: [emptyLine(way)],
});

type Held = Pick<StockOnHand, 'product' | 'location' | 'lot' | 'serial'>;

/** What a line takes, once a row of the stock is chosen for it. */
export const takenFrom = ({ product, location, lot, serial }: Held) => ({
  product_id: product.id,
  product: { ...product, tracking: serial ? 'serial' : lot ? 'lot' : 'none' } as LineProduct,
  location_id: location.id,
  location_name: location.code,
  lot_number: lot?.number ?? '',
  serial_numbers: serial?.number ?? '',
});

/** The line that issues what is still kept by a reservation. */
export const reservedLine = (reservation: ReservationRead, left: string): StockLineValues => ({
  ...emptyLine('out'),
  ...takenFrom(reservation),
  // There is no row to choose: the reservation says what it is.
  stock_id: reservation.id,
  reservation_id: reservation.id,
  free: left,
  quantity: left,
});

export const quantityOf = (line: StockLineValues): string =>
  line.product?.tracking === 'serial'
    ? String(serialsIn(line.serial_numbers).length)
    : normalDecimal(line.quantity);

const costOf = (line: StockLineValues) =>
  line.unit_cost === '' ? null : normalDecimal(line.unit_cost);

const moved = (line: StockLineValues) => ({
  product_id: line.product_id ?? '',
  quantity: quantityOf(line),
  lot_number: orNull(line.lot_number),
  serial_numbers: serialsIn(line.serial_numbers),
});

const heading = (values: StockValues) => ({
  warehouse_id: values.warehouse_id ?? '',
  note: orNull(values.note),
});

export const toReceipt = (values: StockValues): StockReceipt => ({
  ...heading(values),
  lines: values.lines.map((line) => ({
    ...moved(line),
    location_id: line.location_id ?? '',
    expires_on: line.expires_on,
    unit_cost: costOf(line),
  })),
});

export const toIssue = (values: StockValues): StockIssue => ({
  ...heading(values),
  lines: values.lines.map((line) => ({
    ...moved(line),
    location_id: line.location_id ?? '',
    reservation_id: line.reservation_id,
  })),
});

export const toTransfer = (values: StockValues): StockTransfer => ({
  ...heading(values),
  to_warehouse_id: values.to_warehouse_id ?? '',
  lines: values.lines.map((line) => ({
    ...moved(line),
    from_location_id: line.location_id ?? '',
    to_location_id: line.to_location_id ?? '',
  })),
});

/** A line of an adjustment or a count, or a reservation: one place, and one item at most. */
export const toPlace = (line: StockLineValues) => ({
  product_id: line.product_id ?? '',
  location_id: line.location_id ?? '',
  lot_number: orNull(line.lot_number),
  serial_number: serialsIn(line.serial_numbers)[0] ?? null,
});

export const toAdjustment = (values: StockValues) => ({
  ...heading(values),
  reason: ASKED_REASONS[values.reason ?? 'fewer'].reason,
  lines: values.lines.map((line) => ({
    ...toPlace(line),
    quantity: line.way === 'out' ? `-${quantityOf(line)}` : quantityOf(line),
    unit_cost: line.way === 'in' ? costOf(line) : null,
  })),
});
