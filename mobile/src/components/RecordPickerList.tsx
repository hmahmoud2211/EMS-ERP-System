import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { type RecordOption, type RecordSource, useInfiniteListQuery } from '@/api';
import { useListSearch } from '@/hooks/useListSearch';
import { createStyles } from '@/theme';

import { DataList } from './DataList';
import { ListItem } from './ListItem';
import { SearchBar } from './SearchBar';

interface RecordPickerListProps<Item> {
  source: RecordSource<Item>;
  /** The ids of what is chosen now. */
  chosen: readonly string[];
  /** Records shown before the others, such as those chosen when the sheet opened. */
  pinned?: readonly RecordOption[];
  /** Offers "None" first, to clear an optional choice. */
  clearable?: boolean;
  onChoose: (option: RecordOption | null) => void;
}

const NONE: readonly RecordOption[] = [];

/** A record picker's sheet: search, the records page by page, and what is chosen marked. */
export function RecordPickerList<Item>({
  source,
  chosen,
  pinned = NONE,
  clearable = false,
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
  const options = useMemo(() => {
    const found = query.items.map(source.toOption);
    if (search.filtered || pinned.length === 0) return found;
    return [...pinned, ...found.filter((option) => !pinned.some(({ id }) => id === option.id))];
  }, [query.items, source, search.filtered, pinned]);
  return (
    <DataList
      query={{ ...query, items: options }}
      keyExtractor={(option) => option.id}
      renderItem={(option) => (
        <ListItem
          title={option.label}
          subtitle={option.description}
          selected={chosen.includes(option.id)}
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
              selected={chosen.length === 0}
              onPress={() => onChoose(null)}
            />
          )}
        </View>
      }
      filtered={search.filtered}
      onClearFilters={search.clear}
      plain
    />
  );
}

// Rows bring their own inset; the search box lines up with them.
const useStyles = createStyles(({ spacing }) => ({
  search: { paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
}));
