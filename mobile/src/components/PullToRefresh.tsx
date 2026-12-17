import { useState } from 'react';
import { RefreshControl, type RefreshControlProps } from 'react-native';

import { useTheme } from '@/theme';

export interface PullToRefreshProps extends Pick<RefreshControlProps, 'children' | 'style'> {
  /** Settles once everything has been asked for again. */
  onRefresh: () => Promise<unknown>;
  /** How much of the top lies under glass, which the spinner keeps clear of. */
  top: number;
}

/** A scrolling screen's `refreshControl`: it spins for as long as the refresh takes. The scroll
 * view passes the rest of the props itself. */
export function PullToRefresh({ onRefresh, top, ...rest }: PullToRefreshProps) {
  const { colors } = useTheme();
  const [refreshing, setRefreshing] = useState(false);
  const refresh = async () => {
    setRefreshing(true);
    try {
      await onRefresh();
    } finally {
      setRefreshing(false);
    }
  };
  return (
    <RefreshControl
      {...rest}
      refreshing={refreshing}
      onRefresh={() => void refresh()}
      progressViewOffset={top}
      tintColor={colors.primary}
      colors={[colors.primary]}
    />
  );
}
