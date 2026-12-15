import { focusManager, type QueryKey, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState, useSyncExternalStore } from 'react';

import { api, createLiveConnection, type LiveMessage, liveUrl, useIsOnline } from '@/api';
import { approvalTaskKeys } from '@/features/approvals';
import { notificationKeys } from '@/features/notifications';
import { apiSession } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';

const onFocus = (listener: () => void) => focusManager.subscribe(listener);
const isFocused = () => focusManager.isFocused();

/** What a new notification may change: the list and its count, and the decisions that wait. */
const AFTER_NOTIFICATION: readonly QueryKey[] = [notificationKeys.all, approvalTaskKeys.all];

/** Whether the message is about the organization on screen; the socket carries every one's. */
function concernsHere({ type, data }: LiveMessage): boolean {
  const here = apiSession.organizationId();
  return type === 'notification.created' && (here === null || data.organization_id === here);
}

/**
 * Keeps the app's live connection while it is in the foreground, online, and `enabled`
 * (API_CONVENTIONS §14), and refetches what a message says has changed.
 */
export function useLiveUpdates(enabled: boolean): void {
  const queryClient = useQueryClient();
  const focused = useSyncExternalStore(onFocus, isFocused);
  const online = useIsOnline();
  const token = useAuthStore((state) => state.accessToken);
  // One for as long as the app is open: back from the background, it knows that it was connected
  // before, and that something may have been missed.
  const [live] = useState(() => {
    const refetch = () => {
      for (const queryKey of AFTER_NOTIFICATION) void queryClient.invalidateQueries({ queryKey });
    };
    return createLiveConnection({
      url: liveUrl(api.http.defaults.baseURL ?? ''),
      accessToken: apiSession.accessToken,
      refresh: api.refresh,
      onMessage: (message) => {
        if (concernsHere(message)) refetch();
      },
      onReconnect: refetch,
    });
  });
  const connected = enabled && focused && online;
  useEffect(() => {
    if (!connected) return;
    live.start();
    return live.stop;
  }, [connected, live]);
  // A refreshed token goes to the server before it closes the connection on the old one.
  useEffect(() => live.renew(), [live, token]);
}
