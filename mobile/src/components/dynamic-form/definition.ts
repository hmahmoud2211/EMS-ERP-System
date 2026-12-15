import { z } from 'zod';

/**
 * A published form version as the API sends it (D-090): sections of fields of allowlisted types.
 * The app checks it again before rendering it (Rule §4). A field of a type it doesn't know, such
 * as one a newer server allows, is left out rather than failing the whole form; the server still
 * checks every value.
 */
export const FIELD_TYPES = [
  'text',
  'email',
  'phone',
  'number',
  'currency',
  'date',
  'time',
  'date_range',
  'select',
  'multi_select',
  'radio',
  'checkbox',
  'switch',
  'employee',
  'department',
  'file',
] as const;
export type FieldType = (typeof FIELD_TYPES)[number];

const KEY = /^[a-z][a-z0-9_]{0,39}$/;
const DECIMAL = /^-?\d+(\.\d+)?$/;
const label = z.string().min(1).max(200).nullish();
const help = z.string().min(1).max(500).nullish();
const decimal = z.union([z.string().regex(DECIMAL), z.number().int()]).transform(String);

type Scalar = string | boolean | string[];
export type Condition =
  | { field: string; op: string; value: Scalar; currency?: string | null }
  | { all: Condition[] }
  | { any: Condition[] }
  | { not: Condition };

const condition: z.ZodType<Condition> = z.lazy(() =>
  z.union([
    z.object({ all: z.array(condition).min(1) }).strict(),
    z.object({ any: z.array(condition).min(1) }).strict(),
    z.object({ not: condition }).strict(),
    z
      .object({
        field: z.string().regex(KEY),
        op: z.enum(['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'in', 'not_in']),
        value: z.union([z.string(), z.boolean(), z.array(z.string())]),
        currency: z.string().nullish(),
      })
      .strict(),
  ]),
);

const option = z.object({ value: z.string().min(1), label_en: label, label_ar: label });

const field = z.object({
  key: z.string().regex(KEY),
  type: z.enum(FIELD_TYPES),
  label_en: label,
  label_ar: label,
  help_en: help,
  help_ar: help,
  required: z.boolean().default(false),
  visible_when: condition.nullish(),
  required_when: condition.nullish(),
  // The settings of some types; the others ignore them.
  max_length: z.number().int().positive().nullish(),
  multiline: z.boolean().nullish(),
  min: decimal.nullish(),
  max: decimal.nullish(),
  decimals: z.number().int().min(0).max(6).nullish(),
  currencies: z.array(z.string().regex(/^[A-Z]{3}$/)).nullish(),
  is_amount: z.boolean().nullish(),
  options: z.array(option).nullish(),
  searchable: z.boolean().nullish(),
  max_items: z.number().int().positive().nullish(),
  max_files: z.number().int().min(1).max(10).nullish(),
});

export type DynamicField = z.infer<typeof field>;
export type FieldOption = z.infer<typeof option>;

export interface DynamicSection {
  key: string;
  title_en?: string | null;
  title_ar?: string | null;
  fields: DynamicField[];
}

export interface DynamicFormDefinition {
  sections: DynamicSection[];
}

const known = (raw: unknown): raw is { type: FieldType } =>
  typeof raw === 'object' &&
  raw !== null &&
  FIELD_TYPES.includes((raw as { type?: unknown }).type as FieldType);

const definition = z.object({
  sections: z.array(
    z.object({
      key: z.string().regex(KEY),
      title_en: label,
      title_ar: label,
      fields: z
        .array(z.unknown())
        .transform((fields) => fields.filter(known))
        .pipe(z.array(field)),
    }),
  ),
});

/** The definition, checked; null if it doesn't fit the form language at all. */
export function parseFormDefinition(raw: unknown): DynamicFormDefinition | null {
  const parsed = definition.safeParse(raw);
  return parsed.success ? parsed.data : null;
}

/** Every field, in the form's order: conditions refer only to earlier ones. */
export function allFields(form: DynamicFormDefinition): DynamicField[] {
  return form.sections.flatMap((section) => section.fields);
}
