import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ReservationRead } from '../api/stockControlApi';
import { VIEW } from './useCatalogueQueries';
import { reservations, RESERVE } from './useStockQueries';
import { useStockText } from './useStockText';
import { useWarehouseFilter } from './useWarehouseFilter';

/** What is kept in stock for something: what still is, unless another chip is chosen. */
export function useReservationsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const status = useStatusFilter(['active', 'consumed', 'released'] as const, 'active');
  const place = useWarehouseFilter(allowed);
  return {
    allowed,
    search,
    statuses: status.filter,
    warehouse: place.warehouse,
    filtered: search.filtered || status.filtered || place.filtered,
    clear: () => {
      search.clear();
      status.clear();
      place.clear();
    },
    query: reservations.useList(search.term, allowed, { ...status.filters, ...place.filters }),
    row: (reservation: ReservationRead) => ({
      title: text.named(reservation.product),
      subtitle: joinDetails([
        text.quantity(reservation.quantity, reservation.product.unit),
        text.place(reservation.location),
        text.label(reservation.lot?.number, reservation.serial?.number),
      ]),
      meta: reservation.note ?? undefined,
      status: reservation.status,
      onPress: () =>
        router.push({
          pathname: ROUTES.stockReservation,
          params: { reservationId: reservation.id },
        }),
    }),
    create: can(RESERVE)
      ? {
          label: t('inventory.reservations.new'),
          onPress: () => router.push(ROUTES.newStockReservation),
        }
      : null,
  };
}
