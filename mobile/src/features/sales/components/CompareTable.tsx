import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppCard, AppText, StatusBadge } from '@/components';
import type { TranslationKey } from '@/localization';
import { createStyles, type StatusTone } from '@/theme';

import type { Change, CompareGroup } from '../utils/compareRevisions';

const LOOKS: Record<Exclude<Change, 'same'>, { tone: StatusTone; label: TranslationKey }> = {
  changed: { tone: 'warning', label: 'sales.compare.changed' },
  added: { tone: 'success', label: 'sales.compare.added' },
  removed: { tone: 'danger', label: 'sales.compare.removed' },
};

export interface CompareTableProps {
  groups: readonly CompareGroup[];
  /** Translated column headings, such as "Revision 1" and "Revision 2". */
  heads: [string, string];
}

/** Two revisions in two columns, group by group, each difference marked. */
export function CompareTable({ groups, heads }: CompareTableProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const none = t('sales.compare.none');
  return (
    <>
      {groups.map((group) => (
        <AppCard key={group.key} title={group.title}>
          <View style={styles.columns}>
            {heads.map((head) => (
              <AppText key={head} variant="label" tone="secondary" style={styles.cell}>
                {head}
              </AppText>
            ))}
          </View>
          {group.rows.map((row) => {
            const look = row.change === 'same' ? null : LOOKS[row.change];
            const status = look ? t(look.label) : null;
            return (
              <View
                key={row.key}
                style={styles.row}
                accessible
                accessibilityLabel={[
                  row.label,
                  status,
                  `${heads[0]}: ${row.from ?? none}`,
                  `${heads[1]}: ${row.to ?? none}`,
                ]
                  .filter(Boolean)
                  .join(t('app.listSeparator'))}
              >
                <View style={styles.heading}>
                  <AppText variant="bodyStrong" style={styles.label}>
                    {row.label}
                  </AppText>
                  {look && status && <StatusBadge label={status} tone={look.tone} />}
                </View>
                <View style={styles.columns}>
                  <AppText tone="secondary" style={styles.cell}>
                    {row.from ?? none}
                  </AppText>
                  <AppText style={styles.cell}>{row.to ?? none}</AppText>
                </View>
              </View>
            );
          })}
        </AppCard>
      ))}
    </>
  );
}

const useStyles = createStyles(({ colors, spacing }) => ({
  row: {
    gap: spacing.xs,
    paddingTop: spacing.sm,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  heading: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, flexWrap: 'wrap' },
  label: { flexShrink: 1 },
  columns: { flexDirection: 'row', gap: spacing.md },
  cell: { flex: 1 },
}));
