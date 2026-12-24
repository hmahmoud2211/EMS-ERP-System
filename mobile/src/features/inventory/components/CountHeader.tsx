import { useTranslation } from 'react-i18next';

import {
  ActionList,
  type ActionItem,
  AppCard,
  AppText,
  DetailRow,
  FilterBar,
  type FilterBarProps,
  LifecycleBadge,
  MeterBar,
  NoticeCard,
} from '@/components';
import { useFormatters } from '@/localization';

import type { CountRead } from '../api/stockControlApi';
import { useStockText } from '../hooks/useStockText';
import type { CountView } from '../utils/countLines';
import { ScanButton } from './ScanButton';

export interface CountHeaderProps {
  count: CountRead;
  progress: { counted: number; total: number; unsent: number; ready: boolean };
  actions: readonly ActionItem[];
  views: FilterBarProps<CountView>;
  /** For whoever counts, while the count is open. */
  scan: ((code: string) => void) | null;
}

/** Above a count's lines: what is counted, how far it is, and what may be done. */
export function CountHeader({ count, progress, actions, views, scan }: CountHeaderProps) {
  const { t } = useTranslation();
  const text = useStockText();
  const format = useFormatters();
  const { counted, total, unsent, ready } = progress;
  return (
    <>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {text.named(count.warehouse)}
        </AppText>
        <LifecycleBadge status={count.status} />
        {count.note && <AppText>{count.note}</AppText>}
        {ready && (
          <>
            <DetailRow
              label={t('inventory.counts.progress')}
              value={t('inventory.counts.progressOf', {
                counted: format.number(counted),
                total: format.number(total),
              })}
            />
            <MeterBar share={total === 0 ? 0 : counted / total} />
          </>
        )}
      </AppCard>
      {unsent > 0 && (
        <NoticeCard
          title={t('inventory.counts.unsentTitle')}
          message={t('inventory.counts.unsentMessage')}
        />
      )}
      <ActionList title={t('actions.title')} items={actions} />
      {scan && <ScanButton label={t('inventory.counts.scan')} onScanned={scan} />}
      <FilterBar {...views} />
    </>
  );
}
