import type { QueryKey, UseQueryResult } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, useToast } from '@/components';
import { useFormatters } from '@/localization';

import type { ActionHeaders } from './useActionKey';
import { isStepUpCancelled } from './useStepUp';
import { useStepUpMutation } from './useStepUpMutation';

interface Version {
  id: string;
  version_no: number;
  status: 'draft' | 'published' | 'retired';
  published_at: string | null;
}

export interface RecordVersionsOptions {
  query: UseQueryResult<Version[]>;
  /** Whether the user may change the record, and so start a draft. */
  manages: boolean;
  createDraft: (headers: ActionHeaders) => Promise<{ id: string }>;
  refresh: readonly QueryKey[];
  open: (versionId: string) => void;
}

/**
 * The versions of something that is drafted, then published for good, such as a workflow or a
 * form: each as a row, and the one way to change it, which opens its draft or starts one.
 */
export function useRecordVersions(options: RecordVersionsOptions) {
  const { query, manages, createDraft, refresh, open } = options;
  const { t } = useTranslation();
  const toast = useToast();
  const format = useFormatters();
  const start = useStepUpMutation((_: null, headers) => createDraft(headers), refresh);
  const versions = query.data ?? [];
  const draft = versions.find((version) => version.status === 'draft');
  const change = async () => {
    if (draft) return open(draft.id);
    if (start.isPending) return;
    try {
      open((await start.mutateAsync(null)).id);
    } catch (error) {
      if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
    }
  };
  const actions: ActionItem[] =
    manages && query.data
      ? [
          {
            key: 'draft',
            label: t(draft ? 'versions.openDraft' : 'versions.newDraft'),
            icon: 'pencil-outline',
            onPress: () => void change(),
          },
        ]
      : [];
  return {
    actions,
    rows: versions.map((version) => ({
      key: version.id,
      title: t('versions.number', { number: format.number(version.version_no) }),
      detail: version.published_at
        ? t('versions.published', { date: format.date(version.published_at) })
        : undefined,
      status: version.status,
      open: () => open(version.id),
    })),
  };
}

export type RecordVersionRow = ReturnType<typeof useRecordVersions>['rows'][number];
