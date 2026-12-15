import { router } from 'expo-router';
import { useMemo, useState } from 'react';

import { wholeListQuery } from '@/api';
import { APP_ICONS, type AppIconName } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { useRequestCatalogQuery } from './useApprovalQueries';

const isIcon = (name: string | null): name is AppIconName =>
  name !== null && (APP_ICONS as readonly string[]).includes(name);

/** The request types the user may raise, searched on the device: the API sends them all. */
export function useRequestCatalogScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('approvals.requests.create');
  const query = useRequestCatalogQuery(allowed);
  const [search, setSearch] = useState('');
  const term = search.trim().toLocaleLowerCase();
  const items = useMemo(
    () =>
      (query.data ?? [])
        .map((type) => ({
          id: type.id,
          title: name(type.name_en, type.name_ar),
          description:
            type.description_en || type.description_ar
              ? name(type.description_en, type.description_ar)
              : undefined,
          icon: isIcon(type.icon) ? type.icon : ('file-document-outline' as const),
        }))
        .filter((type) =>
          `${type.title} ${type.description ?? ''}`.toLocaleLowerCase().includes(term),
        ),
    [query.data, name, term],
  );
  return {
    allowed,
    query: wholeListQuery(query, items),
    search: { search, setSearch, term, filtered: term !== '', clear: () => setSearch('') },
    open: (requestTypeId: string) =>
      router.push({ pathname: ROUTES.newRequest, params: { requestTypeId } }),
  };
}
