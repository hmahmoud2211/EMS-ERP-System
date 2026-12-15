import { useTranslation } from 'react-i18next';

import { apiErrorMessage, wholeListQuery } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useFormatters } from '@/localization';

import type { SessionRead } from '../api/securityApi';
import { sessionDeviceName, sessionIcon } from '../utils/sessionDevice';
import { useSessionsQuery } from './useSecurityQueries';
import { useEndOtherSessionsMutation, useEndSessionMutation } from './useSessionMutations';

/**
 * Signed-in devices (SCREEN_INVENTORY §2): this one first, then the others by last activity.
 * Ending one is a confirmation away; ending all the others also needs a recent sign-in.
 */
export function useSessionsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const toast = useToast();
  const confirm = useConfirm();
  const sessions = useSessionsQuery();
  const endOne = useEndSessionMutation();
  const endOthers = useEndOtherSessionsMutation();
  // The API orders them by last activity; this device leads.
  const items = [...(sessions.data?.items ?? [])].sort(
    (a, b) => Number(b.current) - Number(a.current),
  );
  const report = (error: unknown) => {
    if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
  };
  const end = async (session: SessionRead) => {
    const device = sessionDeviceName(session, t);
    const confirmed = await confirm({
      title: t('security.sessions.endTitle'),
      message: t('security.sessions.endMessage', { device }),
      confirmLabel: t('security.sessions.end'),
      destructive: true,
    });
    if (!confirmed) return;
    endOne.mutate(session.id, {
      onSuccess: () => toast(t('security.sessions.ended', { device })),
      onError: report,
    });
  };
  const endAll = async () => {
    const confirmed = await confirm({
      title: t('security.sessions.endOthersTitle'),
      message: t('security.sessions.endOthersMessage'),
      confirmLabel: t('security.sessions.endOthers'),
      destructive: true,
    });
    if (!confirmed) return;
    endOthers.mutate(undefined, {
      onSuccess: () => toast(t('security.sessions.othersEnded')),
      onError: report,
    });
  };
  return {
    query: wholeListQuery(sessions, items),
    row: (session: SessionRead) => ({
      title: sessionDeviceName(session, t),
      subtitle: session.current
        ? t('security.sessions.thisDevice')
        : t('security.sessions.lastActive', { when: format.dateTime(session.last_seen_at) }),
      icon: sessionIcon(session),
      onPress: session.current ? undefined : () => void end(session),
    }),
    hasOthers: items.some((session) => !session.current),
    endOthers: () => void endAll(),
    endingOthers: endOthers.isPending,
  };
}
