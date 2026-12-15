import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { approvalTasksApi, type TaskAction, type TaskRead } from '../api/approvalsApi';
import { AFTER_APPROVAL_ACTION } from './useApprovalQueries';

/** The actions that take a comment; handing over takes a person as well. */
export type Decision = 'approve' | 'reject' | 'return' | 'comment';
type Choice = Decision | 'delegate';

/**
 * What an approver may do with a task that waits for them (D-089): approve, reject, send back
 * for changes, comment, or hand it over. Each opens a sheet, so nothing is decided by one tap.
 */
export function useTaskActions(task: TaskRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  // What the open sheet asks; kept while it slides away, so its texts don't change under it.
  const [choice, setChoice] = useState<Choice>('approve');
  const [open, setOpen] = useState(false);
  const choose = (next: Choice) => {
    setChoice(next);
    setOpen(true);
  };
  const onClose = () => setOpen(false);
  const act = useStepUpMutation(
    ({ id, action }: { id: string; action: TaskAction }, headers) =>
      approvalTasksApi.decide(id, action, headers),
    AFTER_APPROVAL_ACTION,
  );
  const pending = task?.status === 'pending';
  const send = async (action: TaskAction) => {
    if (!task) return;
    await act.mutateAsync({ id: task.id, action });
    setOpen(false);
    toast(t(`approvals.done.${action.name}`));
    // Decided, or someone else's now: back to what still waits.
    if (action.name !== 'comment' && router.canGoBack()) router.back();
  };
  const item = (key: Choice, label: string, icon: ActionItem['icon']): ActionItem => ({
    key,
    label,
    icon,
    onPress: () => choose(key),
  });
  const others: ActionItem[] = [
    item('return', t('approvals.actions.return'), 'undo-variant'),
    item('comment', t('approvals.actions.comment'), 'comment-text-outline'),
  ];
  // Choosing a colleague reads the staff directory.
  if (can('employees.directory.view')) {
    others.push(item('delegate', t('approvals.actions.delegate'), 'account-arrow-right-outline'));
  }
  const decision = choice === 'delegate' ? 'approve' : choice;
  return {
    pending,
    decide: choose,
    items: pending ? others : [],
    decision: {
      name: decision,
      visible: open && choice !== 'delegate',
      onClose,
      onSubmit: (comment: string | null) => send({ name: decision, comment }),
    },
    handOver: {
      visible: open && choice === 'delegate',
      onClose,
      onSubmit: (userId: string, comment: string | null) =>
        send({ name: 'delegate', user_id: userId, comment }),
    },
  };
}
