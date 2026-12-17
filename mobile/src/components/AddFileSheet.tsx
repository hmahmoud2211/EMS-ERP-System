import { useTranslation } from 'react-i18next';

import type { LocalFile } from '@/api';
import { usePickFiles } from '@/hooks/usePickFiles';
import type { FileSource } from '@/utils/pickFiles';

import type { AppIconName } from './AppIcon';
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
  const pick = usePickFiles(limit);
  const choose = async (source: FileSource) => {
    const files = await pick(source);
    if (files === null) return;
    onClose();
    if (files.length > 0) onPicked(files);
  };
  return (
    <ChoiceSheet
      visible={visible}
      onClose={onClose}
      title={t('files.add')}
      choices={SOURCES.map(({ key, icon }) => ({ key, icon, title: t(`files.sources.${key}`) }))}
      onChoose={(source) => void choose(source)}
    />
  );
}
