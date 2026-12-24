import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { reservationsApi } from '../api/stockControlApi';
import { VIEW } from './useCatalogueQueries';
import { AFTER_STOCK_CHANGE, MOVE, reservations, RESERVE } from './useStockQueries';
import { useStockText } from './useStockText';

/** What is kept, for what, and what became of it: issued, or released again. */
export function useReservationScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { can } = usePermissions();
  const { reservationId = '' } = useLocalSearchParams<{ reservationId: string }>();
  const allowed = can(VIEW);
  const query = reservations.useOne(reservationId, allowed);
  const reservation = query.data;
  const release = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      reservationsApi.act(id, 'release', { version }, headers),
    AFTER_STOCK_CHANGE,
  );
  const actions: ActionItem[] = [];
  if (reservation?.status === 'active') {
    const { id, version } = reservation;
    if (can(MOVE)) {
      actions.push({
        key: 'issue',
        label: t('inventory.reservations.issue'),
        icon: 'arrow-up',
        onPress: () =>
          router.push({
            pathname: ROUTES.newStockOperation,
            params: { kind: 'issue', reservationId: id },
          }),
      });
    }
    if (can(RESERVE)) {
      actions.push({
        key: 'release',
        label: t('inventory.reservations.release'),
        icon: 'lock-open-outline',
        destructive: true,
        onPress: () =>
          void release.run({
            send: { id, version },
            confirm: {
              title: t('inventory.reservations.releaseTitle'),
              message: t('inventory.reservations.releaseMessage'),
              confirmLabel: t('inventory.reservations.release'),
              destructive: true,
            },
            done: t('inventory.reservations.released'),
          }),
      });
    }
  }
  return {
    allowed,
    query,
    actions,
    reservation: reservation && {
      product: text.named(reservation.product),
      status: reservation.status,
      note: reservation.note,
      rows: [
        ['quantity', text.quantity(reservation.quantity, reservation.product.unit)],
        ['issued', text.quantity(reservation.issued_quantity, reservation.product.unit)],
        ['place', text.place(reservation.location)],
        ['label', text.label(reservation.lot?.number, reservation.serial?.number)],
        ['by', reservation.created_by?.display_name],
        ['when', moment(reservation.created_at)],
      ] as const,
    },
  };
}
