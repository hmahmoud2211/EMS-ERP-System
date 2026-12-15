import { useTranslation } from 'react-i18next';
import { ActivityIndicator, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

/** A spinner for the app's start and short waits; lists get skeletons (DESIGN_SYSTEM §9). */
export function LoadingState() {
  const styles = useStyles();
  const { colors } = useTheme();
  const { t } = useTranslation();
  return (
    <View style={styles.container}>
      <ActivityIndicator color={colors.primary} accessibilityLabel={t('app.loading')} />
    </View>
  );
}

const useStyles = createStyles(() => ({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center' },
}));
