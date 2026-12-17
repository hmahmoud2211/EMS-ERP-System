import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import type { OrderRead } from '../api/servicesApi';
import { useServiceText } from '../hooks/useServiceText';
import { lookOf } from '../utils/orders';

export interface OrderCardProps {
  order: OrderRead;
}

/** Where an order stands: who asked, who does it, and by when. */
export function OrderCard({ order }: OrderCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const text = useServiceText();
  const { department, due_on, closed_at } = order;
  return (
    <AppCard>
      <LifecycleBadge status={lookOf(order.status)} />
      <DetailRow label={t('employeeServices.fields.service')} value={text.service(order.service)} />
      <DetailRow
        label={t('employeeServices.fields.requester')}
        value={order.requester?.display_name}
      />
      <DetailRow
        label={t('employeeServices.fields.department')}
        value={name(department.name_en, department.name_ar)}
      />
      <DetailRow
        label={t('employeeServices.fields.assignee')}
        value={order.assignee?.display_name ?? t('employeeServices.orders.nobody')}
      />
      <DetailRow
        label={t('employeeServices.fields.approvedAt')}
        value={format.dateTime(order.created_at)}
      />
      {due_on && (
        <DetailRow
          label={t('employeeServices.fields.dueOn')}
          value={text.due(order) ?? format.calendarDate(due_on)}
        />
      )}
      {closed_at && (
        <DetailRow
          label={t('employeeServices.fields.closedAt')}
          value={format.dateTime(closed_at)}
        />
      )}
    </AppCard>
  );
}
