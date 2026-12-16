import { useTranslation } from 'react-i18next';

import type { FileRead } from '@/api';
import { useOpenFile } from '@/hooks/useOpenFile';
import { useFormatters } from '@/localization';

import { ListItem } from './ListItem';

export interface FileRowProps {
  file: Pick<FileRead, 'id' | 'file_name' | 'content_type' | 'size_bytes' | 'status'>;
  /** Instead of the file's size, such as "Version 2 · Dana". */
  caption?: string;
  /** A short third line, such as why a version was made. */
  note?: string | null;
}

/** A stored file that opens in the system's viewer once it is checked (D-092); one the check
 * refused says so. */
export function FileRow({ file, caption, note }: FileRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { open, openingId } = useOpenFile();
  const ready = file.status === 'available';
  const detail = caption ?? format.fileSize(file.size_bytes);
  const closed = file.status === 'rejected' ? t('files.rejected') : t('files.waiting');
  return (
    <ListItem
      title={file.file_name}
      subtitle={!ready ? closed : openingId === null ? detail : t('files.opening')}
      meta={note ?? undefined}
      icon="file-document-outline"
      accessibilityHint={ready ? t('files.openHint') : undefined}
      onPress={ready ? () => open(file) : undefined}
    />
  );
}
