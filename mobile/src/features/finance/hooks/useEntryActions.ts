import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { entriesApi, type EntryRead } from '../api/entriesApi';
import { entries } from './useFinanceQueries';

/**
 * What may be done to an entry: a draft is posted, changed by whoever prepared it, or deleted; a
 * posted one is only reversed, unless another module's document made it. `mustBeOther` leaves
 * posting to somebody else (SoD-02).
 */
export function useEntryActions(entry: EntryRead | undefined, mustBeOther: boolean): ActionItem[] {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const posting = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      entriesApi.act(id, 'post', { version }, headers),
    [entries.keys.all],
  );
  const removal = useRecordAction((id: string) => entriesApi.remove(id), [entries.keys.all]);
  if (!entry) return [];
  const { id, version, status } = entry;
  const draft = status === 'draft';
  const open =
    (
      pathname:
        | typeof ROUTES.journalEntry
        | typeof ROUTES.editJournalEntry
        | typeof ROUTES.reverseJournalEntry,
      entryId: string,
    ) =>
    () =>
      router.push({ pathname, params: { entryId } });

  const post = () =>
    void posting.run({
      send: { id, version },
      confirm: {
        title: t('finance.entries.postTitle'),
        message: t('finance.entries.postMessage'),
        confirmLabel: t('finance.entries.post'),
      },
      done: t('finance.entries.posted'),
    });
  const remove = async () => {
    const worked = await removal.run({
      send: id,
      confirm: {
        title: t('finance.entries.deleteTitle'),
        message: t('finance.entries.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (worked && router.canGoBack()) router.back();
  };

  const items: (ActionItem | false)[] = [
    draft &&
      can('finance.journal_entries.post') &&
      !mustBeOther && {
        key: 'post',
        label: t('finance.entries.post'),
        icon: 'book-check-outline',
        onPress: post,
      },
    entry.can_update &&
      can('finance.journal_entries.create') && {
        key: 'edit',
        label: t('actions.edit'),
        icon: 'pencil-outline',
        onPress: open(ROUTES.editJournalEntry, id),
      },
    draft &&
      can('finance.journal_entries.create') && {
        key: 'delete',
        label: t('actions.delete'),
        icon: 'delete-outline',
        destructive: true,
        onPress: () => void remove(),
      },
    entry.reversal_of !== null && {
      key: 'reversed',
      label: t('finance.entries.openReversed', { number: entry.reversal_of.number }),
      icon: 'link-variant',
      onPress: open(ROUTES.journalEntry, entry.reversal_of.id),
    },
    entry.reversed_by !== null && {
      key: 'reversal',
      label: t('finance.entries.openReversal', { number: entry.reversed_by.number }),
      icon: 'link-variant',
      onPress: open(ROUTES.journalEntry, entry.reversed_by.id),
    },
    status === 'posted' &&
      entry.reversal_of === null &&
      entry.source_type === null &&
      can('finance.journal_entries.reverse') && {
        key: 'reverse',
        label: t('finance.entries.reverse'),
        icon: 'backup-restore',
        onPress: open(ROUTES.reverseJournalEntry, id),
      },
  ];
  return items.filter((item) => item !== false);
}
