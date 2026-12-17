import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { type OrderRead, ordersApi } from '../api/servicesApi';
import { MAX_NOTE } from '../schemas/serviceSchemas';
import { isPending } from '../utils/orders';
import { AFTER_ORDER_CHANGE } from './useServiceQueries';

interface Refusal {
  id: string;
  version: number;
  note: string | null;
}

/** What may still be done with an order (D-111): take it, also from a colleague, then say that it
 * is done or why it won't be. The API says who may; nobody does what they asked for themselves. */
export function useOrderActions(order: OrderRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const me = useBootstrapQuery().data?.user.id;
  const [declining, setDeclining] = useState(false);
  const start = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      ordersApi.act(id, 'start', { version }, headers),
    AFTER_ORDER_CHANGE,
  );
  const decline = useStepUpMutation(
    ({ id, ...body }: Refusal, headers) => ordersApi.act(id, 'decline', body, headers),
    AFTER_ORDER_CHANGE,
  );
  const items: ActionItem[] = [];
  if (order && order.can_fulfil && isPending(order.status)) {
    const { id, version } = order;
    if (order.assignee?.id !== me) {
      const taken = order.assignee !== null;
      items.push({
        key: 'start',
        label: t(taken ? 'employeeServices.orders.takeOver' : 'employeeServices.orders.start'),
        icon: 'play-circle-outline',
        onPress: () =>
          void start.run({ send: { id, version }, done: t('employeeServices.orders.started') }),
      });
    }
    items.push(
      {
        key: 'complete',
        label: t('employeeServices.orders.complete'),
        icon: 'check-all',
        onPress: () =>
          router.push({ pathname: ROUTES.completeServiceOrder, params: { orderId: id } }),
      },
      {
        key: 'decline',
        label: t('employeeServices.orders.decline'),
        icon: 'close-circle-outline',
        destructive: true,
        onPress: () => setDeclining(true),
      },
    );
  }
  return {
    items,
    decline: {
      visible: declining,
      onClose: () => setDeclining(false),
      title: t('employeeServices.orders.declineTitle'),
      message: t('employeeServices.orders.declineMessage'),
      label: t('employeeServices.fields.reason'),
      required: true,
      maxLength: MAX_NOTE,
      confirmLabel: t('employeeServices.orders.decline'),
      destructive: true,
      onSubmit: async (note: string | null) => {
        if (!order) return;
        await decline.mutateAsync({ id: order.id, version: order.version, note });
        setDeclining(false);
        toast(t('employeeServices.orders.declined'));
      },
    },
  };
}
