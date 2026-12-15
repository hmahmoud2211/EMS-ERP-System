import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppAvatar, AppText, DashboardWidget, LtrText } from '@/components';
import { createStyles } from '@/theme';

import { useProfileWidget } from '../hooks/useProfileWidget';

export function ProfileWidget() {
  const { t } = useTranslation();
  const styles = useStyles();
  const widget = useProfileWidget();
  if (!widget) return null;
  return (
    <DashboardWidget title={t('home.widgets.profile')} icon="account-outline" onPress={widget.open}>
      <View style={styles.identity}>
        <AppAvatar name={widget.name} />
        <View style={styles.names}>
          <AppText variant="bodyStrong">{widget.name}</AppText>
          <LtrText tone="secondary">{widget.email}</LtrText>
        </View>
      </View>
    </DashboardWidget>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  identity: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  names: { flex: 1, gap: spacing.xxs },
}));
