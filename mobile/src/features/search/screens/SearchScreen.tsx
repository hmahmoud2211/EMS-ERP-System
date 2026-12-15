import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppText,
  DataList,
  EmptyState,
  FilterBar,
  ScreenContainer,
  SearchBar,
} from '@/components';

import { SearchResultRow } from '../components/SearchResultRow';
import { useSearchScreen } from '../hooks/useSearchScreen';

/** Search through everything the user may open: people, documents, requests, and events. */
export function SearchScreen() {
  const { t } = useTranslation();
  const screen = useSearchScreen();
  const title = t('modules.search.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer title={title}>
      <SearchBar {...screen.box} autoFocus />
      {screen.filter.options.length > 1 && <FilterBar {...screen.filter} />}
      {screen.asked ? (
        <DataList
          query={screen.results}
          keyExtractor={(result) => result.entity_id}
          renderItem={(result) => <SearchResultRow result={result} />}
          header={screen.more ? <AppText tone="secondary">{t('search.more')}</AppText> : undefined}
          filtered
          onClearFilters={screen.clear}
          twoLine
        />
      ) : (
        <EmptyState
          icon="magnify"
          title={t('search.startTitle')}
          message={t('search.startMessage')}
        />
      )}
    </ScreenContainer>
  );
}
