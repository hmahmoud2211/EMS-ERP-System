import type { ReactNode } from 'react';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppCard } from './AppCard';
import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { IconTile, type IconTileProps } from './IconTile';
import { WidgetBody, type WidgetRequest } from './WidgetBody';

export interface DashboardWidgetProps extends WidgetRequest {
  /** Translated; a header, so screen readers can move from widget to widget. */
  title: string;
  icon?: AppIconName;
  tone?: IconTileProps['tone'];
  /** Opens the screen behind the widget, from its heading. */
  onPress?: () => void;
  children?: ReactNode;
}

/** One dashboard widget's frame (Rule §4, §19): heading, loading, error with Retry, content. */
export function DashboardWidget({
  title,
  icon,
  tone,
  onPress,
  children,
  ...request
}: DashboardWidgetProps) {
  const styles = useStyles();
  const heading = (
    <>
      {icon && <IconTile icon={icon} tone={tone} />}
      <AppText variant="subtitle" style={styles.title}>
        {title}
      </AppText>
      {onPress && <AppIcon name="chevron-right" />}
    </>
  );
  return (
    <AppCard>
      {onPress ? (
        <Pressable
          onPress={onPress}
          accessibilityRole="button"
          accessibilityLabel={title}
          style={({ pressed }) => [styles.heading, pressed && styles.pressed]}
        >
          {heading}
        </Pressable>
      ) : (
        <View style={styles.heading} accessible accessibilityRole="header">
          {heading}
        </View>
      )}
      <WidgetBody {...request}>{children}</WidgetBody>
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  heading: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
  },
  pressed: { opacity: layout.opacity.pressed },
  title: { flex: 1 },
}));
