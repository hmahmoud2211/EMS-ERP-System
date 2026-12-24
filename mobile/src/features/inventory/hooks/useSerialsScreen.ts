import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { SerialRead, SerialStatus } from '../api/stockApi';
import { SERIAL_STATUSES } from '../constants/stock';
import { VIEW } from './useCatalogueQueries';
import { serials } from './useStockQueries';
import { useStockText } from './useStockText';

/** Every item that is followed by its serial number, or those of one product. */
export function useSerialsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { productId } = useLocalSearchParams<{ productId?: string }>();
  const allowed = usePermissions().can(VIEW);
  const search = useListSearch();
  const [status, setStatus] = useState<SerialStatus | null>(null);
  return {
    allowed,
    search,
    statuses: {
      label: t('inventory.products.show'),
      options: SERIAL_STATUSES.map((value) => ({
        value,
        label: t(`inventory.serials.status.${value}`),
      })),
      value: status,
      onChange: setStatus,
    },
    filtered: search.filtered || status !== null,
    clear: () => {
      search.clear();
      setStatus(null);
    },
    query: serials.useList(search.term, allowed, {
      ...(productId ? { product_id: productId } : {}),
      ...(status ? { status } : {}),
    }),
    row: (serial: SerialRead) => ({
      number: serial.number,
      status: serial.status,
      details: joinDetails([
        text.named(serial.product),
        serial.location && text.place(serial.location),
      ]),
      open: () => router.push({ pathname: ROUTES.serialNumber, params: { serialId: serial.id } }),
    }),
  };
}
