import { View } from 'react-native';

import { createStyles } from '@/theme';

import { BottomSheet } from './BottomSheet';
import { LtrText } from './LtrText';

export interface RevealSheetProps {
  /** Translated: which number it is. */
  title: string;
  /** In full; null keeps the sheet closed. */
  value: string | null;
  /** Forgets the number (`useReveal`). */
  onClose: () => void;
}

/** A number that is kept back, such as a bank account's, in full for as long as the sheet is open. */
export function RevealSheet({ title, value, onClose }: RevealSheetProps) {
  const styles = useStyles();
  return (
    <BottomSheet visible={value !== null} onClose={onClose} title={title}>
      <View style={styles.body}>
        {value !== null && (
          <LtrText variant="title" selectable>
            {value}
          </LtrText>
        )}
      </View>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl },
}));
