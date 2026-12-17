import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import type { ListSort } from '@/hooks/useListSort';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { SortButton } from './SortButton';

export interface ListSummaryProps {
  /** How many records a list has, or a search found; null where the API doesn't count them. */
  total: number | null;
  filtered: boolean;
  sort?: ListSort;
}

/** The line between a list's filters and its rows: how many there are, and their order. */
export function ListSummary({ total, filtered, sort }: ListSummaryProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  return (
    <View style={styles.line}>
      <View style={styles.count}>
        {total !== null && (
          <AppText variant="caption" tone="secondary" accessibilityLiveRegion="polite">
            {t(filtered ? 'states.found' : 'states.total', { count: format.number(total) })}
          </AppText>
        )}
      </View>
      {sort && <SortButton {...sort} />}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  line: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  count: { flex: 1 },
}));
