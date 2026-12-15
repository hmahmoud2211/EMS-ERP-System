import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { DataList, ListGroup, ListItem, ScreenContainer, SearchBar } from '@/components';
import { createStyles } from '@/theme';

import { useTimeZoneScreen } from '../hooks/useTimeZoneScreen';

export function TimeZoneScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const picker = useTimeZoneScreen();
  const header = (
    <View style={styles.header}>
      <SearchBar
        value={picker.search}
        onChangeText={picker.setSearch}
        placeholder={t('preferences.searchTimeZones')}
      />
      <ListGroup>
        <ListItem
          title={picker.deviceLabel}
          icon="cellphone"
          selected={picker.current === null}
          onPress={picker.useDevice}
        />
      </ListGroup>
    </View>
  );
  return (
    <ScreenContainer title={t('preferences.timeZone')}>
      <DataList
        query={picker.query}
        header={header}
        keyExtractor={(zone) => zone}
        renderItem={(zone) => (
          <ListItem
            title={picker.label(zone)}
            selected={zone === picker.current}
            onPress={() => picker.choose(zone)}
          />
        )}
        filtered={picker.filtered}
        onClearFilters={picker.clearSearch}
      />
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  header: { gap: spacing.md, paddingBottom: spacing.md },
}));
