import { useMemo } from 'react';

import type { SelectOption } from '@/components';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { useRequestCatalogQuery } from './useApprovalQueries';

export interface RequestTypeChoice {
  /** Empty unless there are several. */
  options: SelectOption[];
  /** Not known yet: what is sent now could lack a kind that the API asks for. */
  isLoading: boolean;
}

/** The organization's request types for another module's kind of record, when there are several to
 * choose from (`RequestTypeField`). The API takes the only one by itself. */
export function useRequestTypeChoice(entityType: string, needed: boolean): RequestTypeChoice {
  const name = useLocalizedName();
  const { can, moduleOn } = usePermissions();
  const asks = needed && moduleOn('approvals') && can('approvals.requests.create');
  const { data, isLoading } = useRequestCatalogQuery(asks, entityType);
  const options = useMemo(() => {
    const types = data ?? [];
    if (types.length < 2) return [];
    return types.map((type) => ({ value: type.id, label: name(type.name_en, type.name_ar) }));
  }, [data, name]);
  return { options, isLoading };
}
