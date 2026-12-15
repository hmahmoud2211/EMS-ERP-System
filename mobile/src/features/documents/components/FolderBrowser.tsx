import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { createStyles } from '@/theme';

import type { FolderListItem, FolderRead } from '../api/documentsApi';
import { FolderPath } from './FolderPath';

export interface FolderBrowserProps {
  /** The open folder; none at the top. */
  folder: FolderRead | undefined;
  subfolders: readonly FolderListItem[];
  /** What a folder administrator may do here. */
  manage: { add: () => void; edit: (() => void) | undefined } | null;
}

/** Above a folder's documents: where it is, the folders inside it, and managing them. */
export function FolderBrowser({ folder, subfolders, manage }: FolderBrowserProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const open = (folderId: string) =>
    router.push({ pathname: ROUTES.documentFolder, params: { folderId } });
  return (
    <View style={styles.browser}>
      {folder && <FolderPath folder={folder} />}
      {manage && (
        <View style={styles.actions}>
          <AppButton
            label={t('documents.folders.new')}
            icon="folder-plus-outline"
            onPress={manage.add}
            variant="tertiary"
          />
          {manage.edit && (
            <AppButton
              label={t('documents.folders.edit')}
              icon="pencil-outline"
              onPress={manage.edit}
              variant="tertiary"
            />
          )}
        </View>
      )}
      <ListGroup>
        {subfolders.map((inside) => (
          <ListItem
            key={inside.id}
            title={inside.name}
            subtitle={
              inside.confidentiality === 'internal'
                ? undefined
                : t(`documents.levels.${inside.confidentiality}`)
            }
            icon="folder-outline"
            onPress={() => open(inside.id)}
          />
        ))}
      </ListGroup>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  browser: { gap: spacing.md },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
