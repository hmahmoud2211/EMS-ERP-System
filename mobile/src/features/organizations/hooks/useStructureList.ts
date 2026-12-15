import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { DataListQuery, ListFilters } from '@/api';
import type { AppRoute } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import type { TranslationKey } from '@/localization';
import { usePermissions } from '@/permissions';

export interface StructureRowText {
  title: string;
  subtitle: string;
  inactive: boolean;
}

interface Link {
  permission: string;
  route: AppRoute;
  params?: Record<string, string>;
}

export interface StructureListOptions<Item> {
  useList: (term: string, enabled: boolean, filters?: ListFilters) => DataListQuery<Item>;
  filters?: ListFilters;
  describe: (item: Item) => StructureRowText;
  /** Opening a row: its detail or form, with the record's id as `param`. */
  open?: Link & { param: string };
  create?: Link & { label: TranslationKey };
}

/**
 * A structure list (`organizations.view`, PERMISSIONS §4): searched on the API, each row opening
 * the record for whoever may, and "New …" for whoever may add one.
 */
export function useStructureList<Item extends { id: string }>(options: StructureListOptions<Item>) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can('organizations.view');
  const search = useListSearch();
  const { open, create } = options;
  return {
    allowed,
    search,
    query: options.useList(search.term, allowed, options.filters),
    row: (item: Item) => ({
      ...options.describe(item),
      open:
        open && can(open.permission)
          ? () =>
              router.push({
                pathname: open.route,
                params: { ...open.params, [open.param]: item.id },
              })
          : undefined,
    }),
    create:
      create && can(create.permission)
        ? {
            label: t(create.label),
            onPress: () => router.push({ pathname: create.route, params: create.params }),
          }
        : null,
  };
}
