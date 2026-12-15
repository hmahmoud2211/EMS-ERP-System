import { useTranslation } from 'react-i18next';

import type { FileRead } from '@/api';
import { useOpenFile } from '@/hooks/useOpenFile';
import { useFormatters } from '@/localization';

import { ListItem } from './ListItem';

export interface FileRowProps {
  file: Pick<FileRead, 'id' | 'file_name' | 'content_type' | 'size_bytes' | 'status'>;
}

/** A stored file that opens in the system's viewer once it is checked (D-092). */
export function FileRow({ file }: FileRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { open, openingId } = useOpenFile();
  const ready = file.status === 'available';
  const waiting = ready ? t('files.opening') : t('files.waiting');
  return (
    <ListItem
      title={file.file_name}
      subtitle={ready && openingId === null ? format.fileSize(file.size_bytes) : waiting}
      icon="file-document-outline"
      accessibilityHint={ready ? t('files.openHint') : undefined}
      onPress={ready ? () => open(file) : undefined}
    />
  );
}
