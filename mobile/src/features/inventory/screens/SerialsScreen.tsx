import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';
import { isolateLtr } from '@/localization';

import { SerialStatusBadge } from '../components/SerialStatusBadge';
import { useSerialsScreen } from '../hooks/useSerialsScreen';

/** The items that are followed one by one, found by their serial number. */
export function SerialsScreen() {
  const { t } = useTranslation();
  const screen = useSerialsScreen();
  return (
    <ListScreen
      title={t('inventory.serials.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.serials.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.statuses} />}
      keyExtractor={(serial) => serial.id}
      renderItem={(serial) => {
        const { number, details, status, open } = screen.row(serial);
        return (
          <ListItem
            title={isolateLtr(number)}
            subtitle={details}
            trailing={<SerialStatusBadge status={status} />}
            accessibilityLabel={[number, details, t(`inventory.serials.status.${status}`)].join(
              t('app.listSeparator'),
            )}
            onPress={open}
          />
        );
      }}
      empty={{ title: t('inventory.serials.empty'), icon: 'numeric' }}
      twoLine
    />
  );
}
