import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { createQueryKeys, wholeListQuery } from '@/api';
import { useListSearch } from '@/hooks/useListSearch';
import { usePermissions } from '@/permissions';

import { search, SHORTEST_SEARCH } from '../api/searchApi';
import { RECORD_KIND_IDS, RECORD_KINDS, type RecordKindId } from '../utils/recordKinds';

const searchKeys = createQueryKeys('search');

/** One search over everything the user may open; each module decides what that is (D-094). */
export function useSearchScreen() {
  const { t } = useTranslation();
  const { moduleOn } = usePermissions();
  const { search: text, setSearch, term, clear } = useListSearch();
  const [kind, setKind] = useState<RecordKindId | null>(null);
  const asked = term.length >= SHORTEST_SEARCH;
  const query = useQuery({
    queryKey: searchKeys.list({ term, kind }),
    queryFn: ({ signal }) => search(term, kind, signal),
    enabled: asked,
    // The last results stay until the next ones arrive, so typing doesn't make the list flicker.
    placeholderData: keepPreviousData,
  });
  const kinds = RECORD_KIND_IDS.filter((id) => moduleOn(RECORD_KINDS[id].module));
  return {
    allowed: moduleOn('search'),
    box: { value: text, onChangeText: setSearch, placeholder: t('search.placeholder') },
    asked,
    results: wholeListQuery(query, query.data?.items ?? []),
    more: asked && query.data?.has_more === true,
    clear: () => {
      clear();
      setKind(null);
    },
    filter: {
      label: t('search.kind'),
      options: kinds.map((value) => ({ value, label: t(`search.kinds.${value}`) })),
      value: kind,
      onChange: setKind,
    },
  };
}
