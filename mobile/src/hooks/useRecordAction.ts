import type { QueryKey } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { apiProblemMessage } from '@/api';
import { useToast } from '@/components';

import type { ActionHeaders } from './useActionKey';
import { type ConfirmOptions, useConfirm } from './useConfirm';
import { isStepUpCancelled } from './useStepUp';
import { useStepUpMutation } from './useStepUpMutation';

export interface RecordAction<Variables> {
  /** What is sent: plain data, as a repeat of the same is recognized by it. */
  send: Variables;
  /** Asked first, when the action can't be undone or others notice it. */
  confirm?: ConfirmOptions;
  /** Translated: what it says once it worked. */
  done: string;
}

/**
 * An action on a record, such as ending a delegation: confirmed, sent once (`useStepUpMutation`),
 * then a toast says that it worked or why it didn't. `run` resolves true only when it worked.
 */
export function useRecordAction<Variables>(
  send: (variables: Variables, headers: ActionHeaders) => Promise<unknown>,
  refresh: readonly QueryKey[],
) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const mutation = useStepUpMutation(send, refresh);
  const run = async (action: RecordAction<Variables>): Promise<boolean> => {
    if (action.confirm && !(await confirm(action.confirm))) return false;
    try {
      await mutation.mutateAsync(action.send);
    } catch (error) {
      if (!isStepUpCancelled(error)) toast(apiProblemMessage(error, t));
      return false;
    }
    toast(action.done);
    return true;
  };
  return { run, sending: mutation.isPending };
}
