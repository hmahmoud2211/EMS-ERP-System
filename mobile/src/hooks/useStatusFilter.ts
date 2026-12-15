import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { useLifecycleLabel } from './useLifecycleLabel';

/** A list's status chips (`FilterBar`): the choice goes into the list's query, so the API
 * filters. */
export function useStatusFilter<Status extends string>(
  statuses: readonly Status[],
  initial: Status | null = null,
) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const [status, setStatus] = useState<Status | null>(initial);
  return {
    filter: {
      label: t('records.fields.status'),
      options: statuses.map((value) => ({ value, label: label(value) })),
      value: status,
      onChange: setStatus,
    },
    filters: status ? { status } : {},
    filtered: status !== initial,
    clear: () => setStatus(initial),
  };
}
