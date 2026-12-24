import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ListScreen, QueryState, ScreenContainer } from '@/components';

import { CountHeader } from '../components/CountHeader';
import { CountLineRow } from '../components/CountLineRow';
import { CountSheet } from '../components/CountSheet';
import { useCountScreen } from '../hooks/useCountScreen';

/** A count of a warehouse: its lines, found by what is written on them or by scanning, each
 * counted in a sheet. */
export function CountScreen() {
  const { t } = useTranslation();
  const screen = useCountScreen();
  const { allowed, query, count } = screen;
  const title = count?.number ?? t('inventory.counts.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!count) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <>
      <ListScreen
        title={title}
        allowed
        query={screen.lines}
        search={screen.search}
        searchLabel={t('inventory.counts.search')}
        filtered={screen.filtered}
        onClearFilters={screen.clear}
        header={
          <CountHeader
            count={count}
            progress={screen.progress}
            actions={screen.actions}
            views={screen.views}
            scan={screen.scan}
          />
        }
        keyExtractor={({ line }) => line.id}
        renderItem={(shown) => <CountLineRow shown={shown} onCount={screen.choose} />}
        empty={{ title: t('inventory.counts.nothing'), icon: 'clipboard-check-outline' }}
        create={screen.add}
        twoLine
      />
      <CountSheet {...screen.sheet} />
    </>
  );
}
