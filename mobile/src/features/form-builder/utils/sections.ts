import type { FormFieldData, FormSectionData } from '../api/formsApi';

type Sections = readonly FormSectionData[];
const MAX_KEY = 40;

/** Every field in the form's order: a condition may test only the ones before its own. */
export const fieldsOf = (sections: Sections): FormFieldData[] =>
  sections.flatMap((section) => section.fields);

/**
 * A key for a new section, field, or option, which the API stores values by: from its English
 * label when it has one, and never one that is taken.
 */
export function newKey(label: string, fallback: string, taken: readonly string[]): string {
  const words = label
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^[^a-z]+|_+$/g, '')
    .slice(0, MAX_KEY - 4);
  const base = words || fallback;
  if (words && !taken.includes(base)) return base;
  let number = words ? 2 : 1;
  while (taken.includes(`${base}_${number}`)) number += 1;
  return `${base}_${number}`;
}

/** The form with a field changed in its place. */
export function replaceField(sections: Sections, field: FormFieldData): FormSectionData[] {
  return sections.map((section) => ({
    ...section,
    fields: section.fields.map((each) => (each.key === field.key ? field : each)),
  }));
}

/** The form with a field at the end of a section, or in a new section at the end. */
export function addField(
  sections: Sections,
  field: FormFieldData,
  into: string | Omit<FormSectionData, 'fields'>,
): FormSectionData[] {
  if (typeof into !== 'string') return [...sections, { ...into, fields: [field] }];
  return sections.map((section) =>
    section.key === into ? { ...section, fields: [...section.fields, field] } : section,
  );
}

/** The form without a field; a section left empty goes too, as the API allows none. */
export function removeField(sections: Sections, key: string): FormSectionData[] {
  return sections
    .map((section) => ({ ...section, fields: section.fields.filter((each) => each.key !== key) }))
    .filter((section) => section.fields.length > 0);
}

export type Direction = 'earlier' | 'later';

function swapped<Item>(items: readonly Item[], index: number, direction: Direction): Item[] {
  const other = direction === 'earlier' ? index - 1 : index + 1;
  const [item, neighbour] = [items[index], items[other]];
  if (item === undefined || neighbour === undefined) return [...items];
  return items.map((each, at) => (at === index ? neighbour : at === other ? item : each));
}

/** The form with a field one place earlier or later; at its section's edge it joins the next
 * section over. Null when it is at the form's edge already. */
export function moveField(
  sections: Sections,
  key: string,
  direction: Direction,
): FormSectionData[] | null {
  const at = sections.findIndex((section) => section.fields.some((each) => each.key === key));
  const section = sections[at];
  const index = section?.fields.findIndex((each) => each.key === key) ?? -1;
  const field = section?.fields[index];
  if (!section || !field) return null;
  const edge = direction === 'earlier' ? index === 0 : index === section.fields.length - 1;
  if (!edge) {
    const fields = swapped(section.fields, index, direction);
    return sections.map((each, i) => (i === at ? { ...each, fields } : each));
  }
  const next = sections[direction === 'earlier' ? at - 1 : at + 1];
  if (!next) return null;
  const joined = sections.map((each) => {
    if (each.key === next.key) {
      const fields = direction === 'earlier' ? [...each.fields, field] : [field, ...each.fields];
      return { ...each, fields };
    }
    return each.key === section.key
      ? { ...each, fields: each.fields.filter((other) => other.key !== key) }
      : each;
  });
  return joined.filter((each) => each.fields.length > 0);
}

/** The form with a section one place earlier or later, or null at the form's edge. */
export function moveSection(
  sections: Sections,
  key: string,
  direction: Direction,
): FormSectionData[] | null {
  const index = sections.findIndex((section) => section.key === key);
  if (index < 0 || index === (direction === 'earlier' ? 0 : sections.length - 1)) return null;
  return swapped(sections, index, direction);
}
