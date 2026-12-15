import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppIcon, AppText } from '@/components';
import { ROUTES } from '@/config/routes';
import { createStyles } from '@/theme';

import type { FolderRead } from '../api/documentsApi';

/** Where an open folder is: the folders above it, each a way back, then the folder itself. */
export function FolderPath({ folder }: { folder: FolderRead }) {
  const { t } = useTranslation();
  const styles = useStyles();
  const above = [{ id: null, name: t('modules.documents.title') }, ...folder.ancestors];
  const open = (id: string | null) =>
    id === null
      ? router.dismissTo(ROUTES.documents)
      : router.dismissTo({ pathname: ROUTES.documentFolder, params: { folderId: id } });
  return (
    <View style={styles.path}>
      {above.map(({ id, name }) => (
        <View key={id ?? 'top'} style={styles.step}>
          <Pressable
            onPress={() => open(id)}
            accessibilityRole="link"
            accessibilityLabel={name}
            style={styles.link}
          >
            <AppText tone="link">{name}</AppText>
          </Pressable>
          <AppIcon name="chevron-right" size="sm" />
        </View>
      ))}
      <AppText variant="bodyStrong">{folder.name}</AppText>
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  path: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: spacing.xs },
  step: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  link: { minHeight: layout.minTouchTarget, justifyContent: 'center' },
}));
