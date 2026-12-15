import { View } from 'react-native';

import { DashboardWidget, StatCard } from '@/components';
import { createStyles } from '@/theme';

import { useOrganizationWidget } from '../hooks/useOrganizationWidget';

export function OrganizationWidget() {
  const styles = useStyles();
  const widget = useOrganizationWidget();
  return (
    <DashboardWidget
      title={widget.title}
      icon="office-building-outline"
      loading={widget.loading}
      error={widget.error}
      onRetry={widget.retry}
    >
      <View style={styles.stats}>
        {widget.stats.map((stat) => (
          <StatCard key={stat.key} label={stat.label} value={stat.value} icon={stat.icon} />
        ))}
      </View>
    </DashboardWidget>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  stats: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
