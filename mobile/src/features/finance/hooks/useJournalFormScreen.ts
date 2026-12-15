import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { journalsApi } from '../api/structuresApi';
import {
  createJournalSchema,
  EMPTY_JOURNAL,
  JOURNAL_TYPES,
  type JournalValues,
  toJournalBody,
  toJournalValues,
} from '../schemas/journalSchema';
import { journals } from './useFinanceQueries';

const MANAGE = 'finance.accounts.manage';
type Body = ReturnType<typeof toJournalBody>;

const send = {
  create: (body: Body, headers?: Record<string, string>) => journalsApi.create(body, headers),
  update: (id: string, { journal_type: _type, ...body }: Body & { version: number }) =>
    journalsApi.update(id, body),
};

function backToList() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.journals);
}

/** A new journal, or one's code and names, with its status and whether it is the default. */
export function useJournalFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'journalId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: journals.useOne,
    send,
    refresh: [journals.keys.all],
    schema: createJournalSchema,
    empty: EMPTY_JOURNAL,
    toValues: toJournalValues,
    toBody: toJournalBody,
    apiFields: Object.keys(EMPTY_JOURNAL) as (keyof JournalValues)[],
    titles: {
      create: 'finance.journals.new',
      update: 'finance.journals.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: backToList,
  });
  const { record } = form;
  const status = useStatusActions({
    api: journalsApi,
    refresh: journals.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: backToList,
  });
  const { run } = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      journalsApi.act(id, 'make-default', { version }, headers),
    [journals.keys.all],
  );
  const makeDefault: ActionItem[] =
    record && !record.is_default && record.status === 'active'
      ? [
          {
            key: 'default',
            label: t('finance.journals.makeDefault'),
            icon: 'check-decagram-outline',
            onPress: () =>
              void run({
                send: { id: record.id, version: record.version },
                done: t('finance.journals.madeDefault'),
              }),
          },
        ]
      : [];
  return {
    screen: { ...form.screen, actions: [...makeDefault, ...status] },
    control: form.form.control,
    editing: form.editing,
    isDefault: record?.is_default ?? false,
    types: JOURNAL_TYPES.map((value) => ({ value, label: t(`finance.journals.types.${value}`) })),
  };
}
