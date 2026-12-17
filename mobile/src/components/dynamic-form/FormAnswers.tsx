import { useMemo } from 'react';

import type { Schema } from '@/api';
import { useLocalizedName } from '@/localization';

import { AppCard } from '../AppCard';
import { DetailRow } from '../DetailRow';
import { FileRow } from '../FileRow';
import { ListGroup } from '../ListGroup';
import { type DynamicField, parseFormDefinition } from './definition';
import { walkFields } from './state';
import { useFieldValue } from './useFieldValue';

/** What somebody filled in: the values, under the form's version that they were given in. */
export type FilledForm = Pick<
  Schema<'GenericRequestDetail'>,
  'form' | 'values' | 'names' | 'files'
>;

export interface FormAnswersProps {
  filled: FilledForm;
}

const LTR_TYPES: ReadonlySet<string> = new Set(['email', 'phone']);

/** A form as it was filled in: each section with the values given, as a reader sees them. */
export function FormAnswers({ filled }: FormAnswersProps) {
  const name = useLocalizedName();
  const shownValue = useFieldValue();
  const definition = useMemo(() => parseFormDefinition(filled.form), [filled.form]);
  if (definition === null) return null;
  const filesOf = (field: DynamicField) => {
    const ids: unknown = filled.values[field.key];
    return filled.files.filter((file) => Array.isArray(ids) && ids.includes(file.id));
  };
  const visible = new Set(
    walkFields(definition, filled.values)
      .filter((state) => state.visible)
      .map((state) => state.field.key),
  );
  return definition.sections.map((section) => {
    const fields = section.fields.filter((field) => visible.has(field.key));
    if (fields.length === 0) return null;
    const titled = section.title_en || section.title_ar;
    return (
      <AppCard
        key={section.key}
        title={titled ? name(section.title_en, section.title_ar) : undefined}
      >
        {fields.map((field) => (
          <DetailRow
            key={field.key}
            label={name(field.label_en ?? field.key, field.label_ar)}
            value={shownValue(field, filled.values[field.key], filled.names)}
            ltr={LTR_TYPES.has(field.type)}
          >
            {filesOf(field).length > 0 ? (
              <ListGroup>
                {filesOf(field).map((file) => (
                  <FileRow key={file.id} file={file} />
                ))}
              </ListGroup>
            ) : undefined}
          </DetailRow>
        ))}
      </AppCard>
    );
  });
}
