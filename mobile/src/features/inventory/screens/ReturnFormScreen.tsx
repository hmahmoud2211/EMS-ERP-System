import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';
import { usePermissions } from '@/permissions';

import { ReturnForm } from '../components/ReturnForm';
import { MOVE, operations } from '../hooks/useStockQueries';

/** Taking back what was issued: the route says by which operation. */
export function ReturnFormScreen() {
  const { t } = useTranslation();
  const { operationId = '' } = useLocalSearchParams<{ operationId: string }>();
  const allowed = usePermissions().can(MOVE);
  const query = operations.useOne(operationId, allowed);
  const title = t('inventory.returns.new');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (query.data) return <ReturnForm issue={query.data} />;
  return (
    <ScreenContainer title={title}>
      <QueryState query={query} />
    </ScreenContainer>
  );
}
