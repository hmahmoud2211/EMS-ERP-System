import { useMemo } from 'react';

import type { SelectOption } from '@/components';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { useRequestCatalogQuery } from './useApprovalQueries';

/** The organization's request types for another module's kind of record, when there are several to
 * choose from (`RequestTypeField`). The API takes the only one by itself. */
export function useRequestTypeChoice(entityType: string, needed: boolean): SelectOption[] {
  const name = useLocalizedName();
  const { can, moduleOn } = usePermissions();
  const asks = needed && moduleOn('approvals') && can('approvals.requests.create');
  const { data } = useRequestCatalogQuery(asks, entityType);
  return useMemo(() => {
    const types = data ?? [];
    if (types.length < 2) return [];
    return types.map((type) => ({ value: type.id, label: name(type.name_en, type.name_ar) }));
  }, [data, name]);
}
