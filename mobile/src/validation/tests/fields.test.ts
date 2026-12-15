import { z } from 'zod';

import { createI18n } from '@/localization/i18n';
import {
  codeField,
  emailField,
  optionalText,
  orNull,
  phoneField,
  requiredText,
  requireOneName,
} from '@/validation/fields';

const { t } = createI18n('en');
const errorOf = (schema: z.ZodType, value: unknown) =>
  schema.safeParse(value).error?.issues[0]?.message ?? null;

describe('the shared form fields', () => {
  it('trims text and checks its length', () => {
    expect(requiredText(t, 5).parse('  abc ')).toBe('abc');
    expect(errorOf(requiredText(t, 5), '   ')).toBe('Fill in this field.');
    expect(errorOf(requiredText(t, 5), 'abcdef')).toBe('Use at most 5 characters.');
    expect(optionalText(t, 5).parse('  ')).toBe('');
  });

  it('takes a record code as the API does', () => {
    expect(codeField(t).parse(' HQ-01 ')).toBe('HQ-01');
    expect(errorOf(codeField(t), '-HQ')).toMatch(/^Use letters, digits/);
    expect(errorOf(codeField(t), 'A'.repeat(21))).toBe('Use at most 20 characters.');
  });

  it('checks an email, which may stay empty when optional', () => {
    expect(errorOf(emailField(t), 'name@example')).toBe(
      'Enter an email address, such as name@example.com.',
    );
    expect(errorOf(emailField(t), '')).toBe('Fill in this field.');
    expect(emailField(t, { required: false }).parse('')).toBe('');
    expect(errorOf(emailField(t, { required: false }), 'x@')).not.toBeNull();
  });

  it('checks a phone number', () => {
    expect(phoneField(t).parse('+20 (100) 000-0000')).toBe('+20 (100) 000-0000');
    expect(phoneField(t).parse('')).toBe('');
    expect(errorOf(phoneField(t), 'call me')).toMatch(/^Enter a phone number/);
  });

  it('needs a name in English, Arabic, or both', () => {
    const schema = z
      .object({ name_en: z.string(), name_ar: z.string() })
      .superRefine(requireOneName(t, 'name_en', 'name_ar'));
    expect(schema.safeParse({ name_en: '', name_ar: 'المبيعات' }).success).toBe(true);
    const issue = schema.safeParse({ name_en: '', name_ar: '' }).error?.issues[0];
    expect(issue?.path).toEqual(['name_en']);
    expect(issue?.message).toBe('Give a name in English, Arabic, or both.');
  });

  it('sends empty text as null', () => {
    expect(orNull('  ')).toBeNull();
    expect(orNull(' x ')).toBe('x');
  });
});
