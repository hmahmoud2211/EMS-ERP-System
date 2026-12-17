import type { QueryKey } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import type { ResourceApi } from '@/api';
import type { ActionItem } from '@/components';

import { leaveWithoutAsking } from './useDiscardGuard';
import { useRecordAction } from './useRecordAction';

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
  /** Whether the record may be deleted at all; an organization, for one, can't be. */
  deletable: boolean;
  /** Where to go once the record is deleted. */
  onDeleted: () => void;
}

type Change = 'activate' | 'deactivate' | 'delete';

const DONE = { activate: 'activated', deactivate: 'deactivated', delete: 'deleted' } as const;

/**
 * Activate, deactivate, and delete for a set-up record, such as a branch, each confirmed:
 * deactivating keeps the record but stops new people and records; deleting is only for one
 * nothing refers to, and the API says so when it isn't.
 */
export function useStatusActions(options: StatusActionsOptions): ActionItem[] {
  const { api, refresh, record, name, allowed, deletable, onDeleted } = options;
  const { t } = useTranslation();
  const action = useRecordAction(
    async ({ change, id, version }: { change: Change; id: string; version: number }, headers) => {
      if (change === 'delete') await api.remove(id);
      else await api.act(id, change, { version }, headers);
    },
    [refresh],
  );
  if (!record || !allowed) return [];
  const run = async (change: Change, label: string) => {
    const worked = await action.run({
      send: { change, id: record.id, version: record.version },
      confirm: {
        title: t(`records.confirm.${change}Title`, { name }),
        message: t(`records.confirm.${change}Message`),
        confirmLabel: label,
        destructive: change !== 'activate',
      },
      done: t(`records.done.${DONE[change]}`),
    });
    if (!worked || change !== 'delete') return;
    leaveWithoutAsking();
    onDeleted();
  };
  const item = (change: Change, icon: ActionItem['icon']): ActionItem => {
    const label = t(`actions.${change}`);
    return {
      key: change,
      label,
      icon,
      destructive: change === 'delete',
      onPress: () => void run(change, label),
    };
  };
  const toggle =
    record.status === 'active'
      ? item('deactivate', 'pause-circle-outline')
      : item('activate', 'play-circle-outline');
  return deletable ? [toggle, item('delete', 'delete-outline')] : [toggle];
}
