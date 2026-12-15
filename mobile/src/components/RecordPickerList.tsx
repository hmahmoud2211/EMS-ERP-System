import type { QueryKey } from '@tanstack/react-query';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { type ListResponse, type PageRequest, useInfiniteListQuery } from '@/api';
import { useListSearch } from '@/hooks/useListSearch';
import { createStyles } from '@/theme';

import { DataList } from './DataList';
import { ListItem } from './ListItem';
import { SearchBar } from './SearchBar';

export interface RecordOption {
  id: string;
  /** Translated or the record's own name, as the user reads it. */
  label: string;
  description?: string;
}

/** Where a picker finds its records: a searchable, cursor-paged list of the API (Rule §20). */
export interface RecordSource<Item> {
  queryKey: (term: string) => QueryKey;
  fetchPage: (term: string, request: PageRequest) => Promise<ListResponse<Item>>;
  toOption: (item: Item) => RecordOption;
}

interface RecordPickerListProps<Item> {
  source: RecordSource<Item>;
  value: string | null;
  /** Offers "None" first, to clear an optional choice. */
  clearable: boolean;
  onChoose: (option: RecordOption | null) => void;
}

/** A record picker's sheet: search, the records page by page, and the current choice marked. */
export function RecordPickerList<Item>({
  source,
  value,
  clearable,
  onChoose,
}: RecordPickerListProps<Item>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const search = useListSearch();
  const { term } = search;
  const query = useInfiniteListQuery({
    queryKey: source.queryKey(term),
    fetchPage: (request) => source.fetchPage(term, request),
  });
  const options = useMemo(() => query.items.map(source.toOption), [query.items, source]);
  return (
    <DataList
      query={{ ...query, items: options }}
      keyExtractor={(option) => option.id}
      renderItem={(option) => (
        <ListItem
          title={option.label}
          subtitle={option.description}
          selected={option.id === value}
          onPress={() => onChoose(option)}
        />
      )}
      header={
        <View>
          <View style={styles.search}>
            <SearchBar
              value={search.search}
              onChangeText={search.setSearch}
              placeholder={t('forms.search')}
            />
          </View>
          {clearable && !search.filtered && (
            <ListItem
              title={t('forms.none')}
              selected={value === null}
              onPress={() => onChoose(null)}
            />
          )}
        </View>
      }
      filtered={search.filtered}
      onClearFilters={search.clear}
    />
  );
}

// Rows bring their own inset; the search box lines up with them.
const useStyles = createStyles(({ spacing }) => ({
  search: { paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
}));
