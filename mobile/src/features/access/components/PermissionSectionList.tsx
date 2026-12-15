import type { ReactElement } from 'react';
import { SectionList, View } from 'react-native';

import { ListSeparator, type SelectOption, SectionHeader } from '@/components';
import { createStyles } from '@/theme';

import type { DataScope } from '../api/accessApi';
import { PermissionRow, type PermissionRowModel } from './PermissionRow';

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
  return (
    <SectionList
      sections={sections}
      keyExtractor={(row) => row.code}
      renderItem={({ item }) => <PermissionRow row={item} reaches={reaches} />}
      renderSectionHeader={({ section }) => <SectionHeader title={section.title} />}
      ItemSeparatorComponent={ListSeparator}
      ListHeaderComponent={<View style={styles.header}>{header}</View>}
      ListEmptyComponent={empty}
      stickySectionHeadersEnabled={false}
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={styles.content}
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  content: { flexGrow: 1, paddingBottom: spacing.xxl },
  header: { gap: spacing.sm, paddingBottom: spacing.sm },
}));
