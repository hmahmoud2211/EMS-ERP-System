import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListItem, RelatedGroup } from '@/components';
import { ROUTES } from '@/config/routes';

import type { SupplierRead } from '../api/suppliersApi';
import { usePriceRow } from '../hooks/usePriceRow';
import { supplierPrices } from '../hooks/useProcurementQueries';

/** What a supplier asks for its products, the newest first. */
export function SupplierPrices({ supplier }: { supplier: SupplierRead }) {
  const { t } = useTranslation();
  const row = usePriceRow();
  const supplierId = supplier.id;
  return (
    <RelatedGroup
      title={t('procurement.prices.ofSupplier')}
      query={supplierPrices.useList('', supplier.can_view_prices, { supplier_id: supplierId })}
      empty={t('procurement.prices.none')}
      add={
        supplier.can_manage && {
          label: t('procurement.prices.new'),
          onPress: () => router.push({ pathname: ROUTES.newSupplierPrice, params: { supplierId } }),
        }
      }
      renderItem={(price) => <ListItem {...row(price)} />}
    />
  );
}
