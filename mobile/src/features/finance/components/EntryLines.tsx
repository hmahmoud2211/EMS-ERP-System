import type { Control, UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  AppButton,
  FormErrorMessage,
  FormSection,
  ListGroup,
  ListItem,
  StatusBadge,
} from '@/components';
import { joinDetails, useFormatters } from '@/localization';

import { useEntryLines } from '../hooks/useEntryLines';
import type { EntryValues } from '../schemas/entrySchema';
import { EntryLineFields } from './EntryLineFields';
import { EntryTotals } from './EntryTotals';
import { LineAmount } from './LineAmount';

export interface EntryLinesProps {
  control: Control<EntryValues>;
  setValue: UseFormSetValue<EntryValues>;
  /** The organization's base currency, for the first line. */
  base: string;
  currencies: readonly string[];
}

/** An entry's lines: each as a row that opens to be changed, with the totals below them. */
export function EntryLines({ control, setValue, base, currencies }: EntryLinesProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const lines = useEntryLines(control, base);
  return (
    <FormSection title={t('finance.entries.lines.title')}>
      {lines.rows.map(({ key, index, line, invalid, opened, open }) => {
        if (opened) {
          return (
            <EntryLineFields
              key={key}
              control={control}
              setValue={setValue}
              index={index}
              line={line}
              currencies={currencies}
              onClose={lines.close}
              onRemove={() => lines.remove(index)}
            />
          );
        }
        const title = line.account_name || t('finance.entries.lines.noAccount');
        const amount = format.money(line.money.amount || '0', line.money.currency);
        const said = t(`finance.entries.${line.side}`, { amount });
        const problem = invalid && t('finance.entries.lines.incomplete');
        return (
          <ListGroup key={key}>
            <ListItem
              title={title}
              subtitle={joinDetails([line.cost_center_name, line.description])}
              trailing={
                problem ? (
                  <StatusBadge label={problem} tone="danger" />
                ) : (
                  <LineAmount side={line.side} amount={amount} />
                )
              }
              accessibilityLabel={[title, said, problem].filter(Boolean).join(', ')}
              accessibilityHint={t('finance.entries.lines.openHint')}
              onPress={open}
            />
          </ListGroup>
        );
      })}
      {lines.error && <FormErrorMessage message={lines.error} />}
      <AppButton
        label={t('finance.entries.lines.add')}
        icon="plus"
        onPress={lines.add}
        variant="secondary"
      />
      <EntryTotals totals={lines.totals} />
    </FormSection>
  );
}
