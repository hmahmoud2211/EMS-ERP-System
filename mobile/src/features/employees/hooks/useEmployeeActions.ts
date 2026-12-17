import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, type AppIconName, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { usePermissions } from '@/permissions';

import type { EmployeeRead } from '../api/employeesApi';
import { type EmploymentChange, useEmploymentMutation } from './useEmploymentMutation';

type Confirmed = 'suspend' | 'reinstate' | 'delete';

const DONE = { suspend: 'suspended', reinstate: 'reinstated', delete: 'deleted' } as const;

/**
 * The reporting line for everyone, and what HR may do to the record (PERMISSIONS §4.2), each
 * confirmed first. `id` is the route's: the directory has no full record.
 */
export function useEmployeeActions(id: string, employee: EmployeeRead | undefined, name: string) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const { can } = usePermissions();
  const mutation = useEmploymentMutation(id);
  const [ending, setEnding] = useState(false);
  const open = (pathname: string) => () => router.push({ pathname, params: { employeeId: id } });
  const line: ActionItem = {
    key: 'line',
    label: t('employees.actions.reportingLine'),
    icon: 'account-arrow-up-outline',
    onPress: open(ROUTES.reportingLine),
  };
  if (!employee) return { items: [line], end: null };
  const { status, version } = employee;
  const run = async (action: Confirmed, label: string) => {
    const confirmed = await confirm({
      title: t(`employees.confirm.${action}Title`, { name }),
      message: t(`employees.confirm.${action}Message`),
      confirmLabel: label,
      destructive: action !== 'reinstate',
    });
    if (!confirmed) return;
    const change: EmploymentChange =
      action === 'delete' ? { name: action } : { name: action, version };
    await mutation.mutateAsync(change).then(
      () => {
        toast(t(`employees.done.${DONE[action]}`));
        if (action !== 'delete') return;
        if (router.canGoBack()) router.back();
        else router.replace(ROUTES.employees);
      },
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };
  const item = (action: Confirmed, label: string, icon: AppIconName): ActionItem => ({
    key: action,
    label,
    icon,
    destructive: action !== 'reinstate',
    onPress: () => void run(action, label),
  });
  const update = can('employees.update');
  const items: (ActionItem | false | null)[] = [
    update && {
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: open(ROUTES.editEmployee),
    },
    line,
    can('users.view') &&
      employee.user_id !== null && {
        key: 'account',
        label: t('employees.actions.account'),
        icon: 'link-variant',
        onPress: () => router.push({ pathname: ROUTES.user, params: { userId: employee.user_id } }),
      },
    update &&
      status === 'active' &&
      item('suspend', t('employees.actions.suspend'), 'account-cancel-outline'),
    update &&
      status !== 'active' &&
      item('reinstate', t('employees.actions.reinstate'), 'account-reactivate-outline'),
    update &&
      status !== 'left' && {
        key: 'end',
        label: t('employees.actions.end'),
        icon: 'account-off-outline',
        destructive: true,
        onPress: () => setEnding(true),
      },
    can('employees.delete') && item('delete', t('actions.delete'), 'delete-outline'),
  ];
  return {
    items: items.filter((entry): entry is ActionItem => Boolean(entry)),
    end: {
      visible: ending,
      close: () => setEnding(false),
      submit: async (leftOn: string) => {
        await mutation.mutateAsync({ name: 'end', version, leftOn });
        setEnding(false);
        toast(t('employees.done.ended'));
      },
    },
  };
}
