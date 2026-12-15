import { plainDecimal } from '../schemas/decimalText';
import { entryField } from '../schemas/entrySchema';
import { differenceOf, type LedgerLine, totalsOf } from '../utils/ledgerTotals';

const line = (side: 'debit' | 'credit', amount: string, currency = 'EGP'): LedgerLine => ({
  side,
  money: { amount, currency },
});

describe('an entry’s totals', () => {
  it('are exact where floats are not', () => {
    const [total] = totalsOf([line('debit', '0.1'), line('debit', '0.2'), line('credit', '0.3')]);
    expect(total).toEqual({ currency: 'EGP', debit: '0.3000', credit: '0.3000' });
    const large = totalsOf([line('debit', '999999999999999.9999'), line('debit', '0.0001')]);
    expect(large[0]?.debit).toBe('1000000000000000.0000');
  });

  it('are kept apart by currency', () => {
    const lines = [line('debit', '100', 'USD'), line('credit', '5063')];
    expect(totalsOf(lines)).toEqual([
      { currency: 'USD', debit: '100.0000', credit: '0.0000' },
      { currency: 'EGP', debit: '0.0000', credit: '5063.0000' },
    ]);
  });

  it('take either kind of digits, and nothing from what isn’t an amount yet', () => {
    const [total] = totalsOf([line('debit', '١٢٫٥'), line('credit', ''), line('credit', '12.')]);
    expect(total).toMatchObject({ debit: '12.5000', credit: '0.0000' });
  });

  it('say how far apart the sides are', () => {
    const difference = (debit: string, credit: string) =>
      differenceOf({ currency: 'EGP', debit, credit });
    expect(difference('10.5', '10.5000')).toBeNull();
    expect(difference('10.5', '11')).toBe('0.5000');
    expect(difference('11', '10.5')).toBe('0.5000');
  });
});

it('shows a stored decimal without the zeros that only fill its scale', () => {
  expect(['50.12500000', '1500.0000', '1500', '0.0000'].map(plainDecimal)).toEqual([
    '50.125',
    '1500',
    '1500',
    '0',
  ]);
});

it('finds the form’s field for the API’s', () => {
  expect(entryField('lines.12.debit')).toBe('lines.12.money.amount');
  expect(entryField('lines.0.credit')).toBe('lines.0.money.amount');
  expect(entryField('lines.3.currency_code')).toBe('lines.3.money.currency');
  expect(entryField('lines.3.account_id')).toBe('lines.3.account_id');
  expect(entryField('entry_date')).toBe('entry_date');
});
