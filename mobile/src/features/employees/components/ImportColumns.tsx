import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, AppText, DetailRow } from '@/components';
import { isolateLtr, joinDetails } from '@/localization';

import {
  CONTRACT_COLUMNS,
  EMPLOYEE_COLUMNS,
  type ImportColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';

export interface ImportColumnsProps {
  /** Whether the user may record contracts, and so use their columns. */
  contracts: boolean;
  onShare: () => void;
}

/** How to write the file: its headings, and what goes under each. */
export function ImportColumns({ contracts, onShare }: ImportColumnsProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const row = (column: ImportColumn) => (
    <DetailRow
      key={column}
      label={joinDetails([
        isolateLtr(column),
        REQUIRED_COLUMNS.includes(column) && t('employees.import.needed'),
      ])}
      value={t(`employees.import.columns.${column}`)}
    />
  );
  return (
    <AppCard title={t('employees.import.prepare')}>
      <AppText>{t('employees.import.prepareMessage')}</AppText>
      <AppText tone="secondary">{t('employees.import.prepareNumbers')}</AppText>
      <AppButton
        label={t('employees.import.share')}
        icon="share-variant"
        onPress={onShare}
        variant="secondary"
      />
      <AppButton
        label={t(open ? 'employees.import.hideColumns' : 'employees.import.showColumns')}
        onPress={() => setOpen(!open)}
        variant="tertiary"
      />
      {open && EMPLOYEE_COLUMNS.map(row)}
      {open && contracts && (
        <>
          <AppText tone="secondary">{t('employees.import.contractColumns')}</AppText>
          {CONTRACT_COLUMNS.map(row)}
        </>
      )}
    </AppCard>
  );
}
