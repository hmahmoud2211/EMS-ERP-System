import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppText, IconButton, MeterBar } from '@/components';
import { createStyles } from '@/theme';

import type { OpportunityText } from '../hooks/useOpportunityRow';

export interface PipelineCardProps {
  item: OpportunityText;
  /** Offers the other stages; null for whoever may not move it. */
  onMove: (() => void) | null;
}

/** An opportunity on the board. The button stands beside what opens it, not within, so that a
 * screen reader finds both. */
export function PipelineCard({ item, onMove }: PipelineCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { title, customer, value, when, late, likely, share, owner } = item;
  const said = [title, customer, value, when, likely, owner].filter(Boolean);
  return (
    <View style={styles.card}>
      <Pressable
        onPress={item.open}
        accessibilityRole="button"
        accessibilityLabel={said.join(t('app.listSeparator'))}
        style={({ pressed }) => [styles.body, pressed && styles.pressed]}
      >
        <AppText variant="bodyStrong" numberOfLines={2}>
          {title}
        </AppText>
        <AppText variant="caption" tone="secondary" numberOfLines={1}>
          {customer}
        </AppText>
        {value && <AppText variant="label">{value}</AppText>}
        {when && (
          <AppText variant="caption" tone={late ? 'danger' : 'secondary'}>
            {when}
          </AppText>
        )}
        {likely && (
          <View style={styles.likely}>
            <View style={styles.bar}>
              <MeterBar share={share} />
            </View>
            <AppText variant="caption" tone="secondary">
              {likely}
            </AppText>
          </View>
        )}
      </Pressable>
      <View style={styles.foot}>
        <AppText variant="caption" tone="secondary" numberOfLines={1} style={styles.owner}>
          {owner}
        </AppText>
        {onMove && (
          <IconButton
            icon="swap-horizontal"
            label={t('crm.pipeline.moveCard', { title })}
            onPress={onMove}
          />
        )}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  card: {
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  body: { gap: spacing.xs, padding: spacing.md, paddingBottom: spacing.xs },
  pressed: { opacity: layout.opacity.pressed },
  foot: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
    paddingStart: spacing.md,
  },
  likely: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  bar: { flex: 1 },
  owner: { flex: 1 },
}));
