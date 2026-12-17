import { useRef } from 'react';
import { useTranslation } from 'react-i18next';

import type { LocalFile } from '@/api';
import { useToast } from '@/components/AppToast';
import { CameraRefusedError, type FileSource, pickFiles } from '@/utils/pickFiles';

/** Lets the user choose up to `limit` files from one place. Null when that didn't work, which a
 * toast says; none when they changed their mind. */
export function usePickFiles(limit: number) {
  const { t } = useTranslation();
  const toast = useToast();
  const picking = useRef(false);
  return async (source: FileSource): Promise<LocalFile[] | null> => {
    if (picking.current) return null;
    picking.current = true;
    try {
      return await pickFiles(source, limit);
    } catch (error) {
      toast(t(error instanceof CameraRefusedError ? 'files.cameraRefused' : 'files.pickFailed'));
      return null;
    } finally {
      picking.current = false;
    }
  };
}
