import { useMemo } from 'react';

import type { SelectOption } from '@/components';
import { useRequestCatalogQuery } from '@/features/approvals';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';

/** The organization's request types for a correction or for overtime, when there are several to
 * choose from. The API takes the only one by itself. */
export function useRequestTypeChoice(kind: RequestKind, needed: boolean): SelectOption[] {
  const name = useLocalizedName();
  const { can, moduleOn } = usePermissions();
  const asks = needed && moduleOn('approvals') && can('approvals.requests.create');
  const { data } = useRequestCatalogQuery(asks, REQUEST_KINDS[kind].entityType);
  return useMemo(() => {
    const types = data ?? [];
    if (types.length < 2) return [];
    return types.map((type) => ({ value: type.id, label: name(type.name_en, type.name_ar) }));
  }, [data, name]);
}
