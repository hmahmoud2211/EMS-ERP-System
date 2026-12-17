import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen, QueryState, ScreenContainer } from '@/components';

import { DocumentRow } from '../components/DocumentRow';
import { FolderBrowser } from '../components/FolderBrowser';
import { useDocumentsScreen } from '../hooks/useDocumentsScreen';

/** The documents browser: a folder's folders and documents, or what a search finds in all. */
export function DocumentsScreen() {
  const { t } = useTranslation();
  const screen = useDocumentsScreen();
  if (screen.missing) {
    return (
      <ScreenContainer title={screen.title}>
        <QueryState query={screen.missing} />
      </ScreenContainer>
    );
  }
  return (
    <ListScreen
      title={screen.title}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('documents.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.filter} />
          {screen.browsing && (
            <FolderBrowser
              folder={screen.folder}
              subfolders={screen.subfolders}
              manage={screen.manage}
            />
          )}
        </>
      }
      keyExtractor={(document) => document.id}
      renderItem={(document) => (
        <DocumentRow document={document} onPress={() => screen.openDocument(document.id)} />
      )}
      empty={{ title: t('documents.empty'), icon: 'folder-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
