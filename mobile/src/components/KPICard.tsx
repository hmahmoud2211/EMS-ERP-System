import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';
import { IconTile, type IconTileProps } from './IconTile';
import { PressableScale } from './PressableScale';
import { SkeletonBlock } from './states/SkeletonBlock';
import { SkeletonLoader } from './states/SkeletonLoader';
import { WidgetBody, type WidgetRequest } from './WidgetBody';

export interface KPICardProps extends WidgetRequest {
  /** Translated: "My leave". */
  label: string;
  icon: IconTileProps['icon'];
  tone?: IconTileProps['tone'];
  /** Formatted: "18.5 days". */
  value: string;
  /** Under the figure: its period, or what it is of. */
  detail?: string;
  /** Under that, such as a `MeterBar`, `MiniBars`, or a badge. */
  children?: ReactNode;
  /** What the children say, translated, as the card is read out as one. */
  note?: string;
  onPress: () => void;
}

/** One figure that matters, and what is behind it, on half of a `BentoGrid` (DESIGN_SYSTEM §9). */
export function KPICard({
  label,
  icon,
  tone,
  value,
  detail,
  children,
  note,
  onPress,
  ...request
}: KPICardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { query } = request;
  const there = query === undefined ? !request.loading : query.data !== undefined;
  // Then Retry is what can be reached on it.
  const failed = Boolean(query ? !there && query.error : request.error);
  const said =
    there && !failed
      ? [value, detail, note].filter(Boolean).join(t('app.listSeparator'))
      : undefined;
  return (
    <PressableScale
      onPress={onPress}
      accessible={!failed}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityValue={said ? { text: said } : undefined}
      style={styles.card}
    >
      <View style={styles.top}>
        <IconTile icon={icon} tone={tone} />
        <AppIcon name="chevron-right" />
      </View>
      <AppText variant="label" tone="secondary">
        {label}
      </AppText>
      <WidgetBody {...request} skeleton={<KPISkeleton />}>
        <View style={styles.figure}>
          <AppText variant="metric" numberOfLines={1} adjustsFontSizeToFit>
            {value}
          </AppText>
          {detail && (
            <AppText variant="caption" tone="secondary" numberOfLines={2}>
              {detail}
            </AppText>
          )}
        </View>
        {children}
      </WidgetBody>
    </PressableScale>
  );
}

function KPISkeleton() {
  const styles = useStyles();
  return (
    <SkeletonLoader>
      <View style={styles.waiting}>
        <SkeletonBlock shape="metric" width="wide" />
        <SkeletonBlock width="half" />
      </View>
    </SkeletonLoader>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  card: {
    flexGrow: 1,
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  figure: { gap: spacing.xxs },
  waiting: { gap: spacing.sm },
}));
