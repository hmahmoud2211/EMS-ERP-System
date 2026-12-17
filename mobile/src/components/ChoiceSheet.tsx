import { ScrollView, View } from 'react-native';

import { createStyles } from '@/theme';

import type { AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { BottomSheet } from './BottomSheet';
import { ListItem } from './ListItem';

export interface SheetChoice<Key extends string> {
  key: Key;
  /** Translated, or a record's own name. */
  title: string;
  subtitle?: string;
  icon?: AppIconName;
  /** Marks what holds now, where the sheet changes something. */
  selected?: boolean;
}

export interface ChoiceSheetProps<Key extends string> {
  visible: boolean;
  onClose: () => void;
  /** Translated. */
  title: string;
  message?: string;
  choices: readonly SheetChoice<Key>[];
  onChoose: (key: Key) => void;
}

/** A short list of ways to go on, such as where to take a file from: one tap chooses. */
export function ChoiceSheet<Key extends string>({
  visible,
  onClose,
  title,
  message,
  choices,
  onChoose,
}: ChoiceSheetProps<Key>) {
  const styles = useStyles();
  return (
    <BottomSheet visible={visible} onClose={onClose} title={title}>
      {message ? (
        <View style={styles.message}>
          <AppText tone="secondary">{message}</AppText>
        </View>
      ) : null}
      <ScrollView contentContainerStyle={styles.body}>
        {choices.map(({ key, ...choice }) => (
          <ListItem key={key} {...choice} onPress={() => onChoose(key)} />
        ))}
      </ScrollView>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  message: { paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
  body: { paddingBottom: spacing.lg },
}));
