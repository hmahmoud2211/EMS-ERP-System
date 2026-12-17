import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  BentoCell,
  BentoGrid,
  EmptyState,
  ModuleCard,
  ScreenContainer,
  SearchBar,
  SectionHeader,
  StateMessage,
} from '@/components';
import { TabHeader } from '@/navigation/TabHeader';
import { createStyles } from '@/theme';

import { useWorkScreen } from '../hooks/useWorkScreen';

export function WorkScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { groups, search, setSearch, searchable, clear } = useWorkScreen();
  return (
    <ScreenContainer scroll inTabs header={<TabHeader title={t('nav.tabs.work')} />}>
      {searchable && (
        <SearchBar value={search} onChangeText={setSearch} placeholder={t('work.search')} />
      )}
      {groups.length === 0 &&
        (search ? (
          <EmptyState
            variant="noResults"
            action={{ label: t('actions.clearSearch'), onPress: clear }}
          />
        ) : (
          <StateMessage
            icon="view-grid-outline"
            title={t('work.emptyTitle')}
            message={t('work.emptyMessage')}
          />
        ))}
      {groups.map(({ category, title, modules }) => (
        <View key={category} style={styles.group}>
          <SectionHeader title={title} />
          <BentoGrid>
            {modules.map(({ id, ...card }) => (
              <BentoCell key={id}>
                <ModuleCard {...card} />
              </BentoCell>
            ))}
          </BentoGrid>
        </View>
      ))}
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  group: { gap: spacing.md },
}));
