import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, ScreenContainer, StateMessage } from '@/components';
import { createStyles } from '@/theme';

import { ModuleTile } from '../components/ModuleTile';
import { useWorkScreen } from '../hooks/useWorkScreen';

export function WorkScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { groups, open } = useWorkScreen();
  return (
    <ScreenContainer scroll inTabs>
      <AppText variant="headline" accessibilityRole="header">
        {t('nav.tabs.work')}
      </AppText>
      {groups.length === 0 && (
        <StateMessage
          icon="view-grid-outline"
          title={t('work.emptyTitle')}
          message={t('work.emptyMessage')}
        />
      )}
      {groups.map((group) => (
        <View key={group.category} style={styles.group}>
          <AppText variant="subtitle" accessibilityRole="header">
            {t(`nav.categories.${group.category}`)}
          </AppText>
          {group.modules.map((entry) => (
            <ModuleTile key={entry.id} entry={entry} onPress={open} />
          ))}
        </View>
      ))}
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  group: { gap: spacing.sm },
}));
