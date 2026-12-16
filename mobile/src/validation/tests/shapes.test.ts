import { z } from 'zod';

import { createI18n } from '@/localization/i18n';
import type { UploadItem } from '@/utils/uploads';
import { requiredChoice, requiredOneOf, requireOrder } from '@/validation/choices';
import { countryField, currencyField } from '@/validation/codes';
import { phoneField } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

const { t } = createI18n('en');
const errorsOf = (schema: z.ZodType, value: unknown) =>
  (schema.safeParse(value).error?.issues ?? []).map(({ path, message }) => [
    path.join('.'),
    message,
  ]);
const REQUIRED = [['', 'Fill in this field.']];

describe('choices', () => {
  it('need one, unless they may stay open', () => {
    expect(errorsOf(requiredChoice(t), null)).toEqual(REQUIRED);
    expect(errorsOf(requiredChoice(t), '')).toEqual(REQUIRED);
    expect(requiredChoice(t).parse('cairo')).toBe('cairo');
    expect(errorsOf(requiredOneOf(t, ['a', 'b']), null)).toEqual(REQUIRED);
    expect(requiredOneOf(t, ['a', 'b']).parse('b')).toBe('b');
    expect(requiredOneOf(t, ['a', 'b']).safeParse('c').success).toBe(false);
  });

  it('puts days in order, on the later one’s field', () => {
    const day = z.string().nullable();
    const schema = z
      .object({ from: day, to: day, until: day })
      .superRefine(requireOrder(t, 'from', ['to', 'until']));
    const order = "The end can't be before the start.";
    expect(errorsOf(schema, { from: '2026-03-02', to: '2026-03-01', until: '2026-02-28' })).toEqual(
      [
        ['to', order],
        ['until', order],
      ],
    );
    expect(errorsOf(schema, { from: '2026-03-02', to: '2026-03-02', until: null })).toEqual([]);
    expect(errorsOf(schema, { from: null, to: '2026-03-01', until: null })).toEqual([]);
  });
});

describe('codes and phones', () => {
  it('takes a country and a currency code, which may stay empty when optional', () => {
    expect(countryField(t).parse(' eg ')).toBe('eg');
    expect(errorsOf(countryField(t), '')).toEqual([['', 'Use the two-letter code, such as EG.']]);
    expect(errorsOf(countryField(t, { required: false }), '')).toEqual([]);
    expect(errorsOf(countryField(t, { required: false }), 'EGY')).toHaveLength(1);
    expect(errorsOf(currencyField(t), 'EG')).toEqual([
      ['', 'Use the three-letter code, such as EGP.'],
    ]);
    expect(currencyField(t, { required: false }).parse('EGP')).toBe('EGP');
  });

  it('needs a phone number only when asked to', () => {
    expect(errorsOf(phoneField(t), '')).toEqual([]);
    expect(errorsOf(phoneField(t, { required: true }), '  ')[0]).toEqual(REQUIRED[0]);
    expect(errorsOf(phoneField(t, { required: true }), 'abc')).toHaveLength(1);
    expect(phoneField(t, { required: true }).parse('+20 100 000 0000')).toBe('+20 100 000 0000');
  });
});

describe('uploaded files', () => {
  const file = (state: UploadItem['state']): UploadItem => ({
    key: state,
    fileId: state === 'done' ? 'f-1' : null,
    name: 'a.pdf',
    size: 1,
    state,
  });

  it('waits for a file on its way, and for one that failed', () => {
    const wait = [['', 'Wait until the files are uploaded.']];
    expect(errorsOf(uploadedFiles(t), [file('done'), file('uploading')])).toEqual(wait);
    expect(errorsOf(uploadedFiles(t), [file('failed')])).toEqual([
      ['', "A file wasn't uploaded. Try it again or remove it."],
    ]);
    expect(errorsOf(uploadedFiles(t), [file('done')])).toEqual([]);
  });

  it('needs one only when asked to', () => {
    expect(errorsOf(uploadedFiles(t), [])).toEqual([]);
    expect(errorsOf(uploadedFiles(t, { required: true }), [])).toEqual(REQUIRED);
  });
});
