import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';
import { isZeroDecimal } from '@/utils/decimals';

import type { SupplierPriceRead } from '../api/suppliersApi';
import { MANAGE_SUPPLIERS } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** A supplier's price in a list: of what, from which quantity, and when it is valid. It opens for
 * whoever may change it. */
export function usePriceRow() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const changes = usePermissions().can(MANAGE_SUPPLIERS);
  return (price: SupplierPriceRead, { withSupplier = false } = {}) => {
    const from = text.day(price.valid_from) ?? '';
    const to = text.day(price.valid_until);
    const least = isZeroDecimal(price.min_quantity)
      ? null
      : t('procurement.prices.from', {
          quantity: text.quantity(price.min_quantity, price.product.unit),
        });
    return {
      title: text.named(price.product),
      subtitle: joinDetails([
        withSupplier && text.named(price.supplier),
        price.supplier_part_number,
        least,
      ]),
      meta: to
        ? t('procurement.prices.span', { from, to })
        : t('procurement.prices.since', { date: from }),
      value: text.money(price.unit_price),
      onPress: changes
        ? () => router.push({ pathname: ROUTES.supplierPrice, params: { priceId: price.id } })
        : undefined,
    };
  };
}
