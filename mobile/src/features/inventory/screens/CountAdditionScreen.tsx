import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';
import { usePermissions } from '@/permissions';

import { CountAdditionForm } from '../components/CountAdditionForm';
import { useCountQuery } from '../hooks/useCountQueries';
import { COUNT } from '../hooks/useStockQueries';

/** Adds something to a count that it doesn't have: the route says to which. */
export function CountAdditionScreen() {
  const { t } = useTranslation();
  const { countId = '' } = useLocalSearchParams<{ countId: string }>();
  const allowed = usePermissions().can(COUNT);
  const query = useCountQuery(countId, allowed);
  const title = t('inventory.counts.add');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (query.data) return <CountAdditionForm count={query.data} />;
  return (
    <ScreenContainer title={title}>
      <QueryState query={query} />
    </ScreenContainer>
  );
}
