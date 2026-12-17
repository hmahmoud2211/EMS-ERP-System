import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import { useOwnOrder } from '../hooks/useOwnOrder';
import { useServiceText } from '../hooks/useServiceText';
import { lookOf } from '../utils/orders';
import { OrderOutcome } from './OrderOutcome';

export interface OwnOrderCardProps {
  requestId: string;
  /** Nothing is done for a request before it is approved. */
  approved: boolean;
}

/** On the page of one's own request: which department does it, by when, and what came of it.
 * Nothing for a request that only had to be approved. */
export function OwnOrderCard({ requestId, approved }: OwnOrderCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const text = useServiceText();
  const order = useOwnOrder(requestId, approved);
  if (!order) return null;
  const due = text.due(order);
  return (
    <>
      <AppCard title={t('employeeServices.own')}>
        <LifecycleBadge status={lookOf(order.status)} />
        <DetailRow
          label={t('employeeServices.fields.department')}
          value={name(order.department.name_en, order.department.name_ar)}
        />
        {order.assignee && (
          <DetailRow
            label={t('employeeServices.fields.assignee')}
            value={order.assignee.display_name}
          />
        )}
        {due && <DetailRow label={t('employeeServices.fields.dueOn')} value={due} />}
        {order.closed_at && (
          <DetailRow
            label={t('employeeServices.fields.closedAt')}
            value={format.dateTime(order.closed_at)}
          />
        )}
      </AppCard>
      <OrderOutcome order={order} />
    </>
  );
}
