import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import type { LocalFile } from '@/api';
import { createStyles } from '@/theme';
import { CameraRefusedError, type FileSource, pickFiles } from '@/utils/pickFiles';

import type { AppIconName } from './AppIcon';
import { useToast } from './AppToast';
import { BottomSheet } from './BottomSheet';
import { ListItem } from './ListItem';

export interface AddFileSheetProps {
  visible: boolean;
  onClose: () => void;
  /** How many more files fit. */
  limit: number;
  onPicked: (files: LocalFile[]) => void;
}

const SOURCES: readonly { source: FileSource; icon: AppIconName }[] = [
  { source: 'files', icon: 'file-document-outline' },
  { source: 'photos', icon: 'image-outline' },
  { source: 'camera', icon: 'camera-outline' },
];

/** Where to take a file from: the device's files, its photos, or the camera. */
export function AddFileSheet({ visible, onClose, limit, onPicked }: AddFileSheetProps) {
  const { t } = useTranslation();
  const toast = useToast();
  const styles = useStyles();
  const [picking, setPicking] = useState(false);
  const pick = async (source: FileSource) => {
    if (picking) return;
    setPicking(true);
    try {
      const files = await pickFiles(source, limit);
      onClose();
      if (files.length > 0) onPicked(files);
    } catch (error) {
      toast(t(error instanceof CameraRefusedError ? 'files.cameraRefused' : 'files.pickFailed'));
    } finally {
      setPicking(false);
    }
  };
  return (
    <BottomSheet visible={visible} onClose={onClose} title={t('files.add')}>
      <View style={styles.body}>
        {SOURCES.map(({ source, icon }) => (
          <ListItem
            key={source}
            title={t(`files.sources.${source}`)}
            icon={icon}
            onPress={() => void pick(source)}
          />
        ))}
      </View>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { paddingBottom: spacing.lg },
}));
