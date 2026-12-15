import type { QueryKey } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, type ResourceApi } from '@/api';
import { type ActionItem, useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

type StatusApi = Pick<ResourceApi<unknown, unknown, unknown, unknown>, 'act' | 'remove'>;

export interface StatusRecord {
  id: string;
  version: number;
  status: 'active' | 'inactive';
}

export interface StatusActionsOptions {
  api: StatusApi;
  /** The resource's `all` key: its lists and records refresh after each action. */
  refresh: QueryKey;
  record: StatusRecord | undefined;
  /** The record's name in the interface language, for the confirmations. */
  name: string;
  /** The user's manage grant for this kind of record. */
  allowed: boolean;
  /** Whether the record may be deleted at all; organizations can't be. */
  deletable: boolean;
  /** Where to go once the record is deleted. */
  onDeleted: () => void;
}

type Change = 'activate' | 'deactivate' | 'delete';

const DONE = { activate: 'activated', deactivate: 'deactivated', delete: 'deleted' } as const;

/**
 * Activate, deactivate, and delete for a structure record (PERMISSIONS §4), each confirmed:
 * deactivating keeps the record but stops new people and records; deleting is only for one
 * nothing refers to, and the API says so when it isn't.
 */
export function useStatusActions(options: StatusActionsOptions): ActionItem[] {
  const { api, refresh, record, name, allowed, deletable, onDeleted } = options;
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const mutation = useStepUpMutation(
    async ({ change, id, version }: { change: Change; id: string; version: number }) => {
      if (change === 'delete') await api.remove(id);
      else await api.act(id, change, version);
    },
    [refresh],
  );
  if (!record || !allowed) return [];
  const run = async (change: Change, label: string) => {
    const confirmed = await confirm({
      title: t(`organizations.confirm.${change}Title`, { name }),
      message: t(`organizations.confirm.${change}Message`),
      confirmLabel: label,
      destructive: change !== 'activate',
    });
    if (!confirmed) return;
    await mutation.mutateAsync({ change, id: record.id, version: record.version }).then(
      () => {
        toast(t(`organizations.done.${DONE[change]}`));
        if (change === 'delete') onDeleted();
      },
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };
  const item = (change: Change, icon: ActionItem['icon']): ActionItem => {
    const label = t(`actions.${change}`);
    return { key: change, label, icon, onPress: () => void run(change, label) };
  };
  const toggle =
    record.status === 'active'
      ? item('deactivate', 'pause-circle-outline')
      : item('activate', 'play-circle-outline');
  return deletable ? [toggle, item('delete', 'delete-outline')] : [toggle];
}
