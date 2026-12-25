import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { AppCard, AppText, QueryState, RecordPicker, ScreenContainer } from '@/components';

import type { useChosenOrder } from '../hooks/useChosenOrder';

export interface ChooseOrderProps {
  /** Translated: what the order is chosen for. */
  title: string;
  /** Translated: which orders there are to choose from. */
  message: string;
  order: ReturnType<typeof useChosenOrder>;
  /** What else may be done, such as entering an invoice for no order. */
  children?: ReactNode;
}

/** Asks which order something is for, and waits until it is read. */
export function ChooseOrder({ title, message, order, children }: ChooseOrderProps) {
  const { t } = useTranslation();
  if (order.chosen) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={order.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard title={t('procurement.orders.which')}>
        <AppText tone="secondary">{message}</AppText>
        <RecordPicker
          label={t('procurement.orders.one')}
          source={order.source}
          value={null}
          onChange={(option) => option && order.choose(option.id)}
        />
      </AppCard>
      {children}
    </ScreenContainer>
  );
}
