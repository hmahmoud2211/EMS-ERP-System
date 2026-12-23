import { type QueryKey, useQuery } from '@tanstack/react-query';
import { useForm, useWatch } from 'react-hook-form';

import { isApiError } from '@/api';
import type { ImportCheckResult } from '@/components';
import { uploadedIds, type UploadItem } from '@/utils/uploads';

import type { ActionHeaders } from './useActionKey';
import { useRecordAction } from './useRecordAction';

export interface FileImportOptions<Check extends ImportCheckResult> {
  /** Names the check among the queries, such as `employee-import`. */
  name: string;
  api: {
    check: (fileId: string, signal?: AbortSignal) => Promise<Check>;
    run: (fileId: string, headers: ActionHeaders) => Promise<void>;
  };
  /** The module's code for an import the check would stop, such as `crm.import_has_problems`. */
  hasProblems: string;
  /** The lists that the import adds to. */
  refresh: readonly QueryKey[];
  /** Asked first, with what the check found. */
  confirm: (check: Check) => { title: string; message: string; confirmLabel: string };
  done: string;
  onDone: () => void;
}

/**
 * A file to import (D-112, D-132): it is checked as soon as it is uploaded, and imported only once
 * nothing is wrong with it. The API checks again, as something may have changed since.
 */
export function useFileImport<Check extends ImportCheckResult>(options: FileImportOptions<Check>) {
  const { api, hasProblems } = options;
  const { control } = useForm<{ files: UploadItem[] }>({ defaultValues: { files: [] } });
  const [fileId = null] = uploadedIds(useWatch({ control, name: 'files' }));
  const check = useQuery({
    queryKey: [options.name, fileId],
    queryFn: ({ signal }) => api.check(fileId ?? '', signal),
    enabled: fileId !== null,
    // Only the user asks again: it takes a while, and nothing changes the file.
    staleTime: Infinity,
    retry: false,
  });
  const { run, sending } = useRecordAction(async ({ file }: { file: string }, headers) => {
    try {
      await api.run(file, headers);
    } catch (error) {
      // Something changed since the check, such as a department that was closed.
      if (isApiError(error) && error.code === hasProblems) void check.refetch();
      throw error;
    }
  }, options.refresh);
  const found = check.data;
  const start = async () => {
    if (fileId === null || !found) return;
    const imported = await run({
      send: { file: fileId },
      confirm: options.confirm(found),
      done: options.done,
    });
    if (imported) options.onDone();
  };
  return {
    control,
    check: fileId === null ? null : check,
    /** Nothing to import until a check has found nothing wrong. */
    ready: found?.issue_count === 0,
    start: () => void start(),
    sending,
  };
}
