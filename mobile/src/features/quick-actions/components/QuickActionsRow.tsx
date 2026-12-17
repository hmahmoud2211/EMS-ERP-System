import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { QuickActionButton, SectionHeader } from '@/components';
import { createStyles } from '@/theme';

import { useQuickActions } from '../hooks/useQuickActions';

const SHOWN = 4;

/** On Home: the first few of what the user can start; the navigation's middle button has all. */
export function QuickActionsRow() {
  const { t } = useTranslation();
  const styles = useStyles();
  const actions = useQuickActions().slice(0, SHOWN);
  if (actions.length === 0) return null;
  return (
    <View style={styles.section}>
      <SectionHeader title={t('nav.quick.title')} />
      <View style={styles.row}>
        {actions.map(({ id, label, icon, tone, open }) => (
          <View key={id} style={styles.cell}>
            <QuickActionButton label={label} icon={icon} tone={tone} onPress={open} />
          </View>
        ))}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  section: { gap: spacing.sm },
  row: { flexDirection: 'row', gap: spacing.sm },
  cell: { flex: 1 },
}));
