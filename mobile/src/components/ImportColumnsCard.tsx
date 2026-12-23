import { type ReactNode, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { isolateLtr, joinDetails } from '@/localization';

import { AppButton } from './AppButton';
import { AppCard } from './AppCard';
import { AppText } from './AppText';
import { DetailRow } from './DetailRow';

export interface ImportColumnGroup<Column extends string = string> {
  /** Said before the group's columns, such as what they add; none for the first. */
  title?: string;
  columns: readonly Column[];
}

export interface ImportColumnsCardProps<Column extends string = string> {
  /** How to write the file, in the words of what it holds. */
  message: string;
  groups: readonly ImportColumnGroup<Column>[];
  required: readonly Column[];
  /** What goes under the heading. */
  describe: (column: Column) => string;
  onShare: () => void;
}

/** How to write a file to import (D-112, D-132): its headings, and what goes under each. */
export function ImportColumnsCard<Column extends string>({
  message,
  groups,
  required,
  describe,
  onShare,
}: ImportColumnsCardProps<Column>) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const row = (column: Column) => (
    <DetailRow
      key={column}
      label={joinDetails([isolateLtr(column), required.includes(column) && t('imports.needed')])}
      value={describe(column)}
    />
  );
  return (
    <AppCard title={t('imports.prepare')}>
      <AppText>{message}</AppText>
      <AppText tone="secondary">{t('imports.prepareNumbers')}</AppText>
      <AppButton
        label={t('imports.share')}
        icon="share-variant"
        onPress={onShare}
        variant="secondary"
      />
      <AppButton
        label={t(open ? 'imports.hideColumns' : 'imports.showColumns')}
        onPress={() => setOpen(!open)}
        variant="tertiary"
      />
      {open &&
        groups.map(({ title, columns }, index) => (
          <ImportColumnRows key={index} title={title} rows={columns.map(row)} />
        ))}
    </AppCard>
  );
}

function ImportColumnRows({ title, rows }: { title?: string; rows: ReactNode[] }) {
  return (
    <>
      {title && <AppText tone="secondary">{title}</AppText>}
      {rows}
    </>
  );
}
