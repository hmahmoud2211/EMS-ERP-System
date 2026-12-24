import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useMemo, useRef } from 'react';

import { useIsOnline } from '@/api';
import { useKeptParts } from '@/offline';

import { countLinesPath } from '../api/stockControlApi';
import { withKept } from '../utils/countLines';
import { countLinesKey, useCountLinesQuery } from './useCountQueries';

/** A count's lines, with what was counted here and isn't sent yet. */
export function useCountedLines(countId: string, enabled: boolean) {
  const queryClient = useQueryClient();
  const query = useCountLinesQuery(countId, enabled);
  const kept = useKeptParts(countLinesPath(countId));
  const online = useIsOnline();
  const unsent = kept.size;
  const wasOffline = useRef(false);
  useEffect(() => {
    if (unsent > 0) {
      if (!online) wasOffline.current = true;
    } else if (wasOffline.current) {
      // Once everything has arrived, and not after each line, what others counted is asked for too.
      wasOffline.current = false;
      void queryClient.invalidateQueries({ queryKey: countLinesKey(countId) });
    }
  }, [unsent, online, queryClient, countId]);
  const lines = useMemo(() => withKept(query.data ?? [], kept), [query.data, kept]);
  return { query, lines, unsent };
}
