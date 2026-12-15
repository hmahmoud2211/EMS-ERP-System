import { ActivityIndicator, Text, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { useStartupScreen } from '../hooks/useStartupScreen';

export function StartupScreen() {
  const { appName } = useStartupScreen();
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.container} accessibilityRole="progressbar" accessibilityLabel={appName}>
      <Text style={styles.title} accessibilityRole="header">
        {appName}
      </Text>
      <ActivityIndicator color={colors.primary} />
    </View>
  );
}

const useStyles = createStyles((theme) => ({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: theme.spacing.lg,
    backgroundColor: theme.colors.background,
  },
  title: { ...theme.typography.headline, color: theme.colors.textPrimary },
}));
