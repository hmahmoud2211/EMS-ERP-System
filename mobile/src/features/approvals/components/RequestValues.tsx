import { useMemo } from 'react';

import {
  AppCard,
  DetailRow,
  type DynamicField,
  FileRow,
  ListGroup,
  parseFormDefinition,
  walkFields,
} from '@/components';
import { useLocalizedName } from '@/localization';

import type { RequestRead } from '../api/approvalsApi';
import { useFieldValue } from '../hooks/useFieldValue';

export interface RequestValuesProps {
  /** The request, or the one an approval carries: its values under the form they were given in. */
  request: Pick<RequestRead, 'form' | 'values' | 'names' | 'files'>;
}

const LTR_TYPES: ReadonlySet<string> = new Set(['email', 'phone']);

/** What was asked for: each section of the form with the values given, as a reader sees them. */
export function RequestValues({ request }: RequestValuesProps) {
  const name = useLocalizedName();
  const shownValue = useFieldValue();
  const definition = useMemo(() => parseFormDefinition(request.form), [request.form]);
  if (definition === null) return null;
  const filesOf = (field: DynamicField) => {
    const ids: unknown = request.values[field.key];
    return request.files.filter((file) => Array.isArray(ids) && ids.includes(file.id));
  };
  const visible = new Set(
    walkFields(definition, request.values)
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
            value={shownValue(field, request.values[field.key], request.names)}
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
