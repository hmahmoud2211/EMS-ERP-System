import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Platform, Share } from 'react-native';

import { apiErrorMessage, type FileRead, filesApi, isApiError } from '@/api';
import { useToast } from '@/components/AppToast';
import { downloadToOpen } from '@/storage/openedFiles';

type OpenedFile = Pick<FileRead, 'id' | 'file_name' | 'content_type'>;

/**
 * Opens a file in the system's own viewer, or on iOS its share sheet for a kind it can't show,
 * such as a drawing. The API checks and records each download (D-092).
 */
export function useOpenFile() {
  const { t } = useTranslation();
  const toast = useToast();
  const [openingId, setOpeningId] = useState<string | null>(null);
  const open = async (file: OpenedFile) => {
    if (openingId !== null) return;
    setOpeningId(file.id);
    try {
      const url = await filesApi.downloadUrl(file.id);
      const local = await downloadToOpen(url, file.file_name);
      const mimeType = file.content_type;
      if (await local.canPreview({ mimeType })) {
        await local.preview({ mimeType, title: file.file_name });
      } else if (Platform.OS === 'ios') await Share.share({ url: local.uri });
      else toast(t('files.noViewer'));
    } catch (error) {
      toast(isApiError(error) ? apiErrorMessage(error, t) : t('files.openFailed'));
    } finally {
      setOpeningId(null);
    }
  };
  return { open: (file: OpenedFile) => void open(file), openingId };
}
