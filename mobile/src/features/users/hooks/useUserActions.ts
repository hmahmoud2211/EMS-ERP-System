import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, type AppIconName, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { usePermissions } from '@/permissions';

import type { UserAction, UserRead } from '../api/usersApi';
import { isLocked } from '../utils/userState';
import { useUserActionMutation } from './useUserMutations';

type Confirmed = UserAction | 'revoke-sessions';

const CONFIRMED = {
  reactivate: { confirm: 'reactivate', done: 'reactivated', destructive: false },
  unlock: { confirm: 'unlock', done: 'unlocked', destructive: false },
  'revoke-sessions': { confirm: 'signOut', done: 'signedOut', destructive: true },
  'reset-mfa': { confirm: 'resetMfa', done: 'mfaReset', destructive: true },
} as const satisfies Record<Confirmed, { confirm: string; done: string; destructive: boolean }>;

/** What an administrator may do to this account (PERMISSIONS §2), each confirmed first. */
export function useUserActions(user: UserRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const { can } = usePermissions();
  const selfId = useBootstrapQuery().data?.user.id;
  const mutation = useUserActionMutation(user?.id ?? '');
  const [suspending, setSuspending] = useState(false);
  if (!user) return null;
  const name = user.display_name;
  const report = (error: unknown) => {
    if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
  };
  const run = async (action: Confirmed, label: string) => {
    const { confirm: key, done, destructive } = CONFIRMED[action];
    const confirmed = await confirm({
      title: t(`users.confirm.${key}Title`, { name }),
      message: t(`users.confirm.${key}Message`),
      confirmLabel: label,
      destructive,
    });
    if (!confirmed) return;
    await mutation
      .mutateAsync({ name: action, version: user.version })
      .then(() => toast(t(`users.done.${done}`)), report);
  };
  const item = (key: Confirmed, icon: AppIconName): ActionItem => {
    const label = t(`users.actions.${CONFIRMED[key].confirm}`);
    return { key, label, icon, onPress: () => void run(key, label) };
  };
  const self = user.id === selfId;
  const items: (ActionItem | false)[] = [
    can('users.update') && {
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editUser, params: { userId: user.id } }),
    },
    can('access.assignments.view') && {
      key: 'roles',
      label: t('users.actions.roles'),
      icon: 'shield-key-outline',
      onPress: () => router.push({ pathname: ROUTES.userRoles, params: { userId: user.id } }),
    },
    can('users.unlock') && isLocked(user) && item('unlock', 'lock-open-outline'),
    can('users.suspend') &&
      user.status === 'suspended' &&
      item('reactivate', 'account-check-outline'),
    can('users.suspend') &&
      user.status === 'active' &&
      !self && {
        key: 'suspend',
        label: t('users.actions.suspend'),
        icon: 'account-cancel-outline',
        destructive: true,
        onPress: () => setSuspending(true),
      },
    can('users.sessions.revoke') && item('revoke-sessions', 'logout'),
    can('users.reset_mfa') && user.mfa_enabled && item('reset-mfa', 'shield-off-outline'),
  ];
  return {
    items: items.filter((entry) => entry !== false),
    suspend: {
      name,
      visible: suspending,
      close: () => setSuspending(false),
      submit: async (reason: string) => {
        await mutation.mutateAsync({ name: 'suspend', version: user.version, reason });
        setSuspending(false);
        toast(t('users.done.suspended'));
      },
    },
  };
}
