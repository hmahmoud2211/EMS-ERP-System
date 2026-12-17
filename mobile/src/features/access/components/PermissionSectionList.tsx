import type { ReactElement } from 'react';
import { SectionList, View } from 'react-native';
import Animated from 'react-native-reanimated';

import { ListGap, type SelectOption, SectionHeader } from '@/components';
import { useListFrame } from '@/hooks/useScreenFrame';
import { createStyles } from '@/theme';

import type { DataScope } from '../api/accessApi';
import { PermissionRow, type PermissionRowModel } from './PermissionRow';

const AnimatedSectionList = Animated.createAnimatedComponent(
  SectionList<PermissionRowModel, { title: string }>,
);

export interface PermissionSectionListProps {
  sections: readonly { title: string; data: readonly PermissionRowModel[] }[];
  reaches: readonly SelectOption<DataScope>[];
  /** Above the list, such as its search field. */
  header: ReactElement;
  /** Shown when no permission matches. */
  empty: ReactElement;
}

/** The whole permission catalogue, module by module, each with its switch. */
export function PermissionSectionList({
  sections,
  reaches,
  header,
  empty,
}: PermissionSectionListProps) {
  const styles = useStyles();
  const frame = useListFrame();
  return (
    <AnimatedSectionList
      sections={sections}
      keyExtractor={(row) => row.code}
      renderItem={({ item }) => <PermissionRow row={item} reaches={reaches} />}
      renderSectionHeader={({ section }) => (
        <View style={styles.heading}>
          <SectionHeader title={section.title} />
        </View>
      )}
      ItemSeparatorComponent={ListGap}
      ListHeaderComponent={<View style={styles.header}>{header}</View>}
      ListEmptyComponent={empty}
      stickySectionHeadersEnabled={false}
      keyboardShouldPersistTaps="handled"
      style={frame.style}
      contentContainerStyle={[styles.content, frame.content]}
      scrollIndicatorInsets={frame.indicator}
      onScroll={frame.onScroll}
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  content: { flexGrow: 1 },
  heading: { paddingTop: spacing.lg, paddingBottom: spacing.sm },
  header: { gap: spacing.sm, paddingBottom: spacing.sm },
}));
