import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Share } from 'react-native';

import type { ImportCheckResult, ImportColumnGroup } from '@/components';
import type { AppRoute } from '@/config/routes';

import { type FileImportOptions, useFileImport } from './useFileImport';

export interface ImportScreenOptions<
  Check extends ImportCheckResult,
  Column extends string,
> extends Pick<FileImportOptions<Check>, 'name' | 'api' | 'hasProblems' | 'refresh'> {
  purpose: string;
  /** The user's grant to add these records. */
  allowed: boolean;
  /** Where the records are, once imported. */
  list: AppRoute;
  /** Translated. `prepare` says how to write the file, and `advice` how to put it right. */
  texts: Record<'title' | 'intro' | 'prepare' | 'advice' | 'confirmTitle' | 'done', string>;
  /** What the file holds, such as how many customers. */
  counts: (check: Check) => string;
  /** Asked before it is imported. */
  confirmMessage: (check: Check) => string;
  groups: readonly ImportColumnGroup<Column>[];
  required: readonly Column[];
  describe: (column: Column) => string;
}

/** A module's import from a file, for `FileImportScreen`: checked as soon as the file is there, and
 * imported only once nothing is wrong with it. */
export function useImportScreen<Check extends ImportCheckResult, Column extends string>({
  texts,
  ...options
}: ImportScreenOptions<Check, Column>) {
  const { t } = useTranslation();
  const file = useFileImport({
    name: options.name,
    api: options.api,
    hasProblems: options.hasProblems,
    refresh: options.refresh,
    confirm: (found) => ({
      title: texts.confirmTitle,
      message: options.confirmMessage(found),
      confirmLabel: t('imports.run'),
    }),
    done: texts.done,
    onDone: () => router.replace(options.list),
  });
  return {
    screen: {
      title: texts.title,
      allowed: options.allowed,
      onSave: file.start,
      saveLabel: t('imports.run'),
      readOnly: !file.ready,
      saving: file.sending,
      // Nothing typed is lost with the file, which is on the device.
      unsaved: false,
    },
    intro: texts.intro,
    purpose: options.purpose,
    control: file.control,
    check: file.check,
    ready: options.counts,
    advice: texts.advice,
    columns: {
      message: texts.prepare,
      groups: options.groups,
      required: options.required,
      describe: options.describe,
      /** To send to a computer: pasted into a sheet, each heading is in a cell of its own. */
      onShare: () => {
        const headings = options.groups.flatMap(({ columns }) => columns);
        void Share.share({ message: headings.join('\t') });
      },
    },
  };
}
