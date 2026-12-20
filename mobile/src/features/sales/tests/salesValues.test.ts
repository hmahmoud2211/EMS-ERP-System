import { type CompareText, compareRevisions } from '../utils/compareRevisions';
import { EMPTY_QUOTATION, toQuotationBody, toQuotationValues } from '../utils/salesValues';
import { line, quotation, revision, section } from './salesFixtures';

const TEXT: CompareText = {
  money: (amount, currency) => `${amount} ${currency}`,
  day: (value) => value,
  line: (each, currency) => `${each.quantity} × ${each.unit_price} = ${each.amount} ${currency}`,
  labels: new Proxy({} as CompareText['labels'], { get: (_, key) => String(key) }),
};

describe('the quotation form', () => {
  it('sends one discount in Western digits, and leaves the owner to the API', () => {
    const values = { ...EMPTY_QUOTATION, customer_id: 'c-1', discount: 'amount' as const };
    const { customer_id: customer, fields } = toQuotationBody({
      ...values,
      discount_percent: '5',
      discount_amount: '١٥٠٠٫٥٠',
      tax_percent: ' ',
    });
    expect(customer).toBe('c-1');
    expect(fields).toMatchObject({
      discount_percent: null,
      discount_amount: '1500.50',
      tax_percent: null,
      contact_id: null,
    });
    expect(fields).not.toHaveProperty('owner_user_id');
  });

  it('reads a revision back with its kind of discount', () => {
    const values = toQuotationValues(quotation({}, { discount_percent: '7.50' }));
    expect(values).toMatchObject({ discount: 'percent', discount_percent: '7.5' });
  });
});

describe('two revisions side by side', () => {
  it('matches lines by description: dearer, added, and removed', () => {
    const earlier = revision({
      sections: [
        section({ lines: [line(), line({ id: 'ln-9', description: 'Old cable' })] }),
        section({ id: 'sc-9', title: 'Spares', lines: [] }),
      ],
    });
    const later = revision({
      sections: [
        section({
          lines: [line({ unit_price: '2600.0000' }), line({ id: 'ln-2', description: 'Gauge' })],
        }),
      ],
    });
    const [, instruments, spares] = compareRevisions(earlier, later, TEXT);
    const changes = Object.fromEntries(
      (instruments?.rows ?? []).map((row) => [row.label, row.change]),
    );
    expect(changes).toMatchObject({
      'Level transmitter': 'changed',
      Gauge: 'added',
      'Old cable': 'removed',
    });
    expect(spares?.title).toBe('Spares');
    expect(spares?.rows.at(-1)).toMatchObject({ change: 'removed', to: null });
  });

  it('leaves costs out for whoever sees none', () => {
    const costless = revision({ cost_total: undefined, margin: undefined });
    const [totals] = compareRevisions(costless, costless, TEXT);
    expect(totals?.rows.map((row) => row.key)).not.toContain('cost');
    expect(totals?.rows.every((row) => row.change === 'same')).toBe(true);
  });
});
