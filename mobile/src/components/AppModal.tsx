import { type ReactNode, use } from 'react';
import { useTranslation } from 'react-i18next';
import { Modal, View } from 'react-native';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { NO_INSETS } from '@/hooks/useScreenFrame';
import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';
import { IconButton } from './IconButton';

export interface AppModalProps {
  visible: boolean;
  onClose: () => void;
  /** Translated; read out as the modal's heading. */
  title: string;
  /** Mounted only while the modal is open. */
  children: ReactNode;
}

/**
 * A full screen for one focused task inside another, such as reading a barcode into a form
 * (DESIGN_SYSTEM §9): what was entered below it stays. Close, the back button, or the screen
 * reader's escape gesture leaves it. Standard create and edit flows push a screen instead.
 */
export function AppModal({ visible, onClose, title, children }: AppModalProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { spacing } = useTheme();
  const { top, bottom } = use(SafeAreaInsetsContext) ?? NO_INSETS;
  const clear = { paddingTop: top + spacing.sm, paddingBottom: bottom + spacing.lg };
  return (
    <Modal visible={visible} animationType="slide" onRequestClose={onClose}>
      <View style={[styles.screen, clear]} accessibilityViewIsModal onAccessibilityEscape={onClose}>
        <View style={styles.header}>
          <AppText variant="title" accessibilityRole="header" style={styles.title}>
            {title}
          </AppText>
          <IconButton icon="close" label={t('actions.close')} onPress={onClose} />
        </View>
        {children}
      </View>
    </Modal>
  );
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  screen: {
    flex: 1,
    gap: spacing.lg,
    paddingHorizontal: layout.screenGutter,
    backgroundColor: colors.background,
  },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
}));
