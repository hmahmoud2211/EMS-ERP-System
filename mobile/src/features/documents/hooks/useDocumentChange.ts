import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { type DocumentRead, documentsApi } from '../api/documentsApi';
import { documents } from './useDocumentQueries';

export type DocumentChange =
  | { name: 'submit'; request_type_id?: string }
  | { name: 'withdraw'; comment: string | null }
  | { name: 'archive' | 'restore' | 'delete' };

type Confirmed = 'submit' | 'archive' | 'restore' | 'delete';

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.documents);
}

/** Sends a change to a document at the version shown, and says how it went. */
export function useDocumentChange(document: DocumentRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const mutation = useStepUpMutation(
    async (sent: { id: string; version: number; change: DocumentChange }, headers) => {
      const { name, ...body } = sent.change;
      if (name === 'delete') await documentsApi.remove(sent.id);
      else await documentsApi.act(sent.id, name, { version: sent.version, ...body }, headers);
    },
    [documents.keys.all, ...AFTER_APPROVAL_ACTION],
  );
  /** Throws what went wrong, for a sheet that shows it. */
  const send = async (change: DocumentChange) => {
    if (!document) return;
    await mutation.mutateAsync({ id: document.id, version: document.version, change });
    toast(t(`documents.done.${change.name}`));
    if (change.name === 'delete') leave();
  };
  const run = async (change: DocumentChange) => {
    try {
      await send(change);
    } catch (error) {
      if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
    }
  };
  const ask = async (name: Confirmed) => {
    const confirmed = await confirm({
      title: t(`documents.confirm.${name}Title`),
      message: t(`documents.confirm.${name}Message`),
      confirmLabel: t(`documents.actions.${name}`),
      destructive: name === 'delete',
    });
    if (confirmed) await run({ name });
  };
  return { send, run, ask };
}
