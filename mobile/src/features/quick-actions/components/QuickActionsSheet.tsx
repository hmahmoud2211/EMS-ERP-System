import { useTranslation } from 'react-i18next';
import { ScrollView } from 'react-native';
import Animated, { FadeInDown } from 'react-native-reanimated';

import { BottomSheet, QuickActionButton } from '@/components';
import { createStyles, useTheme } from '@/theme';

import { type QuickAction } from '../hooks/useQuickActions';

export interface QuickActionsSheetProps {
  visible: boolean;
  onClose: () => void;
  actions: readonly QuickAction[];
}

// Each tile follows the one before it by this much, in ms.
const STAGGER = 30;

/** The sheet behind the navigation's middle button: what the user can start from here. */
export function QuickActionsSheet({ visible, onClose, actions }: QuickActionsSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { motion } = useTheme();
  return (
    <BottomSheet visible={visible} onClose={onClose} title={t('nav.quick.title')}>
      <ScrollView contentContainerStyle={styles.grid}>
        {actions.map((action, index) => (
          <Animated.View
            key={action.id}
            entering={FadeInDown.duration(motion.duration.normal).delay(index * STAGGER)}
            style={styles.cell}
          >
            <QuickActionButton
              label={action.label}
              icon={action.icon}
              tone={action.tone}
              onPress={() => {
                onClose();
                action.open();
              }}
            />
          </Animated.View>
        ))}
      </ScrollView>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    rowGap: spacing.sm,
    paddingHorizontal: spacing.md,
    paddingBottom: spacing.xl,
  },
  // Three to a row, each with half the gap on either side.
  cell: { width: '33.33%', paddingHorizontal: spacing.xs },
}));
