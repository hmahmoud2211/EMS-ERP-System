import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { LocalFile } from '@/api';
import { CameraRefusedError, type FileSource, pickFiles } from '@/utils/pickFiles';

import type { AppIconName } from './AppIcon';
import { useToast } from './AppToast';
import { ChoiceSheet } from './ChoiceSheet';

export interface AddFileSheetProps {
  visible: boolean;
  onClose: () => void;
  /** How many more files fit. */
  limit: number;
  onPicked: (files: LocalFile[]) => void;
}

const SOURCES: readonly { key: FileSource; icon: AppIconName }[] = [
  { key: 'files', icon: 'file-document-outline' },
  { key: 'photos', icon: 'image-outline' },
  { key: 'camera', icon: 'camera-outline' },
];

/** Where to take a file from: the device's files, its photos, or the camera. */
export function AddFileSheet({ visible, onClose, limit, onPicked }: AddFileSheetProps) {
  const { t } = useTranslation();
  const toast = useToast();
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
    <ChoiceSheet
      visible={visible}
      onClose={onClose}
      title={t('files.add')}
      choices={SOURCES.map(({ key, icon }) => ({ key, icon, title: t(`files.sources.${key}`) }))}
      onChoose={(source) => void pick(source)}
    />
  );
}
