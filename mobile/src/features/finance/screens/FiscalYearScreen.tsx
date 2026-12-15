import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppText,
  LifecycleBadge,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useFiscalYearScreen } from '../hooks/useFiscalYearScreen';

/** One fiscal year: its monthly periods, open or locked. */
export function FiscalYearScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, periods, locks, actions } = useFiscalYearScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!periods) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      {locks && <AppText tone="secondary">{t('finance.periods.intro')}</AppText>}
      <ListGroup title={t('finance.periods.title')}>
        {periods.map(({ key, status, ...period }) => (
          <ListItem key={key} {...period} trailing={<LifecycleBadge status={status} />} />
        ))}
      </ListGroup>
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
