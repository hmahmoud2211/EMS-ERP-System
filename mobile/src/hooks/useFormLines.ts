import { useState } from 'react';
import {
  type Control,
  type FieldValues,
  useFieldArray,
  useFormState,
  useWatch,
} from 'react-hook-form';

export interface FormLinesOptions<Line> {
  emptyLine: () => Line;
  /** The most lines that the API takes. */
  max: number;
  /** Whether a line says something already: a form whose first doesn't yet opens it. */
  isStarted: (line: Line) => boolean;
}

export interface FormLine<Line> {
  key: string;
  index: number;
  line: Line;
  invalid: boolean;
  opened: boolean;
  open: () => void;
  remove: () => void;
}

/** The `lines` of a form, such as a purchase request's: one open at a time to be written, the
 * others as rows. Shown by `FormLines`. */
export function useFormLines<Values extends { lines: Line[] }, Line extends object>(
  form: Control<Values>,
  { emptyLine, max, isStarted }: FormLinesOptions<Line>,
) {
  // What a line holds is the caller's to know.
  const control = form as unknown as Control<{ lines: FieldValues[] }>;
  const { fields, append, remove } = useFieldArray({ control, name: 'lines' });
  const lines = useWatch({ control, name: 'lines' });
  const { errors } = useFormState({ control, name: 'lines' });
  const [opened, setOpened] = useState<number | null>(() => {
    const first = lines[0];
    return first && isStarted(first as Line) ? null : 0;
  });
  return {
    rows: fields.map((field, index): FormLine<Line> => ({
      key: field.id,
      index,
      line: (lines[index] ?? field) as Line,
      invalid: errors.lines?.[index] !== undefined,
      opened: index === opened,
      open: () => setOpened(index),
      remove: () => {
        setOpened(null);
        remove(index);
      },
    })),
    close: () => setOpened(null),
    add:
      fields.length < max
        ? () => {
            setOpened(fields.length);
            append(emptyLine(), { shouldFocus: false });
          }
        : null,
    error: errors.lines?.root?.message ?? errors.lines?.message,
  };
}
export type FormLinesState<Line> = Omit<ReturnType<typeof useFormLines>, 'rows'> & {
  rows: FormLine<Line>[];
};
