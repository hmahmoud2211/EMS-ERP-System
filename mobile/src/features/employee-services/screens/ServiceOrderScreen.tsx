import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  FormAnswers,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';

import { OrderCard } from '../components/OrderCard';
import { OrderOutcome } from '../components/OrderOutcome';
import { useOrderScreen } from '../hooks/useOrderScreen';

/** One thing to do for an employee: what they asked for, and what came of it. */
export function ServiceOrderScreen() {
  const { t } = useTranslation();
  const title = t('employeeServices.orders.one');
  const { allowed, query, order, actions } = useOrderScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!order) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={order.number}>
      <OrderCard order={order} />
      <OrderOutcome order={order} />
      <FormAnswers filled={order.request} />
      <ActionList title={t('actions.title')} items={actions.items} />
      <ReasonSheet {...actions.decline} />
    </ScreenContainer>
  );
}
