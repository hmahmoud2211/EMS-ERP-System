import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { useStartupScreen } from '../hooks/useStartupScreen';

export function StartupScreen() {
  const { appName } = useStartupScreen();
  return (
    <View style={styles.container} accessibilityRole="progressbar" accessibilityLabel={appName}>
      <Text accessibilityRole="header">{appName}</Text>
      <ActivityIndicator />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center' },
});
