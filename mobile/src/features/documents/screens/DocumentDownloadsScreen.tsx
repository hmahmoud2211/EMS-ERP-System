import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { useDownloadsQuery } from '../hooks/useDocumentQueries';

/** Who was given a file of a document to download, the latest first (`documents.update`). */
export function DocumentDownloadsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const { documentId = '' } = useLocalSearchParams<{ documentId: string }>();
  const allowed = can('documents.update');
  return (
    <ListScreen
      title={t('documents.actions.downloads')}
      allowed={allowed}
      query={useDownloadsQuery(documentId, allowed)}
      keyExtractor={(download) => download.id}
      renderItem={(download) => (
        <ListItem
          title={download.user?.display_name ?? t('documents.someone')}
          subtitle={joinDetails([
            t('documents.version', { number: format.number(download.version_no) }),
            download.file_name,
          ])}
          meta={format.dateTime(download.occurred_at)}
          icon="download-outline"
        />
      )}
      empty={{ title: t('documents.noDownloads'), icon: 'download-outline' }}
      twoLine
    />
  );
}
