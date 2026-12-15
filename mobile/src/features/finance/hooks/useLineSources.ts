import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useCostCenterSource } from '@/features/organizations';
import { useRecordOption } from '@/hooks/useRecordOption';
import { usePermissions } from '@/permissions';

import { accounts } from './useFinanceQueries';

const USABLE = { is_postable: true, status: 'active' } as const;

/** What a line chooses from: the accounts that take entries, the cost centers for whoever may see
 * them, and its two sides. */
export function useLineSources() {
  const { t } = useTranslation();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const costCenters = useCostCenterSource();
  return {
    accounts: useMemo(() => accounts.source(toOption, USABLE), [toOption]),
    costCenters: can('organizations.view') ? costCenters : null,
    sides: (['debit', 'credit'] as const).map((value) => ({
      value,
      label: t(`finance.entries.sides.${value}`),
    })),
  };
}
