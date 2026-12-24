import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { isolateLtr } from '@/localization';
import { usePermissions } from '@/permissions';
import { haptics } from '@/utils/haptics';

import type { CountLine } from '../api/stockControlApi';
import { type CountView, linesIn, linesWith } from '../utils/countLines';
import { useCountActions } from './useCountActions';
import { useCountedLines } from './useCountedLines';
import { useCountQuery } from './useCountQueries';
import { VIEW } from './useCatalogueQueries';
import { COUNT } from './useStockQueries';

/** A count on its way: its lines are searched, scanned, and counted on the device, with or without
 * a network. */
export function useCountScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { countId = '' } = useLocalSearchParams<{ countId: string }>();
  const allowed = can(VIEW);
  const query = useCountQuery(countId, allowed);
  const count = query.data;
  const { query: linesQuery, lines, unsent } = useCountedLines(countId, allowed);
  const search = useListSearch();
  const [view, setView] = useState<CountView | null>(null);
  const [counting, setCounting] = useState<CountLine | null>(null);
  const open = count?.status === 'open';
  const counts = open && can(COUNT);
  const views: CountView[] = open ? ['to_count', 'counted'] : ['differs'];
  const counted = lines.filter(({ quantity }) => quantity !== null).length;
  const uncounted = lines.length - counted;
  const scan = (code: string) => {
    const [first, ...more] = linesWith(lines, code);
    if (!first) return toast(t('inventory.counts.notOnIt', { code: isolateLtr(code) }));
    haptics.success();
    // The same product in several bins: whoever counts says which.
    if (more.length > 0) return search.setSearch(code);
    return setCounting(first.line);
  };
  return {
    allowed,
    query,
    count,
    search,
    views: {
      label: t('inventory.products.show'),
      options: views.map((value) => ({ value, label: t(`inventory.counts.views.${value}`) })),
      value: view,
      onChange: setView,
    },
    filtered: search.filtered || view !== null,
    clear: () => {
      search.clear();
      setView(null);
    },
    lines: wholeListQuery(linesQuery, linesIn(lines, view, search.term)),
    progress: { counted, total: lines.length, unsent, ready: linesQuery.data !== undefined },
    actions: useCountActions(count, { uncounted: linesQuery.data ? uncounted : 1, unsent }),
    scan: counts ? scan : null,
    choose: counts ? setCounting : null,
    sheet: { line: counting, onClose: () => setCounting(null), countId },
    add: counts
      ? {
          label: t('inventory.counts.add'),
          onPress: () => router.push({ pathname: ROUTES.addToStockCount, params: { countId } }),
        }
      : null,
  };
}
