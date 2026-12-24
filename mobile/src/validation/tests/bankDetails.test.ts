import { createI18n } from '@/localization/i18n';

import { createBankDetailsSchema, EMPTY_BANK_DETAILS, toBankDetailsBody } from '../bankDetails';

const { t } = createI18n('en');

describe('a bank account', () => {
  const schema = createBankDetailsSchema(t);
  const account = { ...EMPTY_BANK_DETAILS, bank_name: 'First Bank', holder_name: 'Hana Adel' };
  const errors = (values: typeof account) =>
    schema
      .safeParse(values)
      .error?.issues.map(({ path, message }) => `${path.join('.')}: ${message}`);

  it('needs its number once, while it is new', () => {
    expect(errors(account)).toEqual(['number: Fill in this field.']);
    expect(errors({ ...account, number: '12-3' })).toEqual([
      'number: Enter 5 to 34 digits and letters.',
    ]);
    expect(errors({ ...account, is_new: false })).toBeUndefined();
  });

  it('takes a SWIFT code of 8 or 11 characters', () => {
    const swift = (swift_code: string) => errors({ ...account, number: '12345', swift_code });
    expect(swift('TESTEGCX')).toBeUndefined();
    expect(swift('TESTEGCX001')).toBeUndefined();
    expect(swift('TESTEGCX0')).toEqual([
      "swift_code: Enter the bank's 8 or 11 characters, such as NBEGEGCX.",
    ]);
  });

  it('sends the number without the spaces people group it with', () => {
    const body = toBankDetailsBody({ ...account, number: 'EG38 0019-0005' });
    expect(body).toMatchObject({ number: 'EG3800190005', swift_code: null, currency_code: null });
  });
});
