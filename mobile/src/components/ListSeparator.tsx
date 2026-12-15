import { View } from 'react-native';

import { createStyles } from '@/theme';

/** The hairline between list rows. */
export function ListSeparator() {
  const styles = useStyles();
  return <View style={styles.line} />;
}

const useStyles = createStyles(({ colors, layout }) => ({
  line: { height: layout.borderWidth.thin, backgroundColor: colors.border },
}));
