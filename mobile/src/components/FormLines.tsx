import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import type { FormLine, FormLinesState } from '@/hooks/useFormLines';

import { AppButton } from './AppButton';
import { AppCard } from './AppCard';
import { FormErrorMessage } from './FormErrorMessage';
import { FormLineRow, type FormLineText } from './FormLineRow';
import { FormSection } from './FormSection';

export interface FormLinesProps<Line> {
  /** Translated; "Lines" by default. */
  title?: string;
  /** From `useFormLines`. */
  lines: FormLinesState<Line>;
  /** The fields of the line being written. */
  renderFields: (row: FormLine<Line>) => ReactNode;
  /** How a line reads while it isn't open. */
  describe: (line: Line) => FormLineText;
}

/** The lines of a form, such as a stock operation's: each as a row that opens to be written, with
 * adding and removing them. */
export function FormLines<Line>({ title, lines, renderFields, describe }: FormLinesProps<Line>) {
  const { t } = useTranslation();
  return (
    <FormSection title={title ?? t('lines.title')}>
      {lines.rows.map((row) =>
        row.opened ? (
          <AppCard key={row.key}>
            {renderFields(row)}
            <AppButton label={t('actions.done')} onPress={lines.close} variant="secondary" />
            <AppButton label={t('lines.remove')} onPress={row.remove} variant="tertiary" />
          </AppCard>
        ) : (
          <FormLineRow
            key={row.key}
            {...describe(row.line)}
            invalid={row.invalid}
            onPress={row.open}
          />
        ),
      )}
      {lines.error && <FormErrorMessage message={lines.error} />}
      {lines.add && (
        <AppButton label={t('lines.add')} icon="plus" onPress={lines.add} variant="secondary" />
      )}
    </FormSection>
  );
}
