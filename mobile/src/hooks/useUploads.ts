import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, type FileRead, filesApi, isApiError, type LocalFile } from '@/api';
import { dropLocalCopy } from '@/storage/openedFiles';
import type { UploadItem } from '@/utils/uploads';

/** Why the API refused the file itself, if it said: the field's message is the useful one. */
function reasonOf(error: unknown): string | null {
  return isApiError(error) ? (error.details[0]?.message ?? null) : null;
}

let counter = 0;

/**
 * Uploads the files of one field, each on its own, and keeps the field's list in step: what is on
 * its way, what arrived, and what failed and may be tried again. Leaving the form stops them.
 */
export function useUploads(
  purpose: string,
  value: readonly UploadItem[],
  onChange: (items: UploadItem[]) => void,
) {
  const { t } = useTranslation();
  const [progress, setProgress] = useState<Readonly<Record<string, number>>>({});
  // Uploads finish in any order, long after the render that started them.
  const latest = useRef(value);
  const running = useRef(new Map<string, AbortController>());
  const sources = useRef(new Map<string, LocalFile>());
  useEffect(() => {
    latest.current = value;
  }, [value]);
  useEffect(() => {
    const controllers = running.current;
    return () => controllers.forEach((controller) => controller.abort());
  }, []);
  const change = useCallback(
    (next: UploadItem[]) => {
      latest.current = next;
      onChange(next);
    },
    [onChange],
  );
  const patch = (key: string, part: Partial<UploadItem>) =>
    change(latest.current.map((item) => (item.key === key ? { ...item, ...part } : item)));

  const send = async (key: string, file: LocalFile) => {
    if (file.size === 0) {
      patch(key, { state: 'failed', problem: t('files.empty') });
      return;
    }
    const controller = new AbortController();
    running.current.set(key, controller);
    try {
      const saved: FileRead = await filesApi.upload(purpose, file, {
        signal: controller.signal,
        onProgress: (share) => setProgress((shares) => ({ ...shares, [key]: share })),
      });
      if (controller.signal.aborted) return;
      patch(key, {
        fileId: saved.id,
        name: saved.file_name,
        size: saved.size_bytes,
        state: 'done',
      });
      sources.current.delete(key);
      dropLocalCopy(file.uri);
    } catch (error) {
      if (controller.signal.aborted) return;
      patch(key, { state: 'failed', problem: reasonOf(error) ?? apiErrorMessage(error, t) });
    } finally {
      running.current.delete(key);
    }
  };
  return {
    progress,
    add: (files: readonly LocalFile[]) => {
      const items = files.map((file): UploadItem => {
        counter += 1;
        const key = `upload-${counter}`;
        sources.current.set(key, file);
        return { key, fileId: null, name: file.name, size: file.size, state: 'uploading' };
      });
      change([...latest.current, ...items]);
      items.forEach(({ key }, index) => {
        const file = files[index];
        if (file) void send(key, file);
      });
    },
    retry: (key: string) => {
      const file = sources.current.get(key);
      if (!file) return;
      patch(key, { state: 'uploading', problem: undefined });
      void send(key, file);
    },
    remove: (key: string) => {
      running.current.get(key)?.abort();
      const file = sources.current.get(key);
      if (file) dropLocalCopy(file.uri);
      sources.current.delete(key);
      change(latest.current.filter((item) => item.key !== key));
    },
  };
}
