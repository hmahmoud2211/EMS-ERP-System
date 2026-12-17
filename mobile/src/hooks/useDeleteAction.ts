import type { QueryKey } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';

import { leaveWithoutAsking } from './useDiscardGuard';
import { useRecordAction } from './useRecordAction';

export interface DeleteActionOptions {
  send: (id: string) => Promise<void>;
  /** The keys refreshed afterwards, such as the resource's `all`. */
  refresh: readonly QueryKey[];
  /** The record, once it is there and the user may delete it. */
  record: { id: string } | null | undefined;
  /** What it is called, translated, for the question. */
  name: string;
  /** What deleting it means, translated. */
  message: string;
  /** Where to go once it is deleted. */
  onDeleted: () => void;
}

/** Deleting a record that has no other status, such as a holiday: an action for its form, asked
 * first. `useStatusActions` is for one that can be deactivated instead. */
export function useDeleteAction(options: DeleteActionOptions): ActionItem[] {
  const { record, name, message, onDeleted } = options;
  const { t } = useTranslation();
  const action = useRecordAction((id: string) => options.send(id), options.refresh);
  if (!record) return [];
  const label = t('actions.delete');
  const run = async () => {
    const worked = await action.run({
      send: record.id,
      confirm: {
        title: t('records.confirm.deleteTitle', { name }),
        message,
        confirmLabel: label,
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (!worked) return;
    leaveWithoutAsking();
    onDeleted();
  };
  return [
    { key: 'delete', label, icon: 'delete-outline', destructive: true, onPress: () => void run() },
  ];
}
