import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';
import { useLocalizedName } from '@/localization';

import type { ProductRead } from '../api/catalogueApi';
import { SpecificationsCard } from './SpecificationsCard';

/** What a product is, who makes it, how it is counted, and what else is known about it. */
export function ProductDetails({ product }: { product: ProductRead }) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { category, unit, manufacturer } = product;
  return (
    <>
      <AppCard>
        <DetailRow
          label={t('inventory.products.fields.category')}
          value={name(category.name_en, category.name_ar)}
        />
        <DetailRow
          label={t('inventory.products.fields.manufacturer')}
          value={manufacturer && name(manufacturer.name_en, manufacturer.name_ar)}
        />
        <DetailRow label={t('inventory.products.fields.brand')} value={product.brand} />
        <DetailRow label={t('inventory.products.fields.model')} value={product.model_number} ltr />
        <DetailRow label={t('inventory.products.fields.part')} value={product.part_number} ltr />
        <DetailRow label={t('inventory.products.fields.barcode')} value={product.barcode} ltr />
      </AppCard>
      <AppCard>
        <DetailRow
          label={t('inventory.products.fields.unit')}
          value={name(unit.name_en, unit.name_ar)}
        />
        {product.kind !== 'service' && (
          <DetailRow
            label={t('inventory.products.fields.tracking')}
            value={t(`inventory.products.trackings.${product.tracking}`)}
          />
        )}
      </AppCard>
      {product.description && (
        <AppCard title={t('inventory.products.fields.description')}>
          <AppText>{product.description}</AppText>
        </AppCard>
      )}
      <SpecificationsCard specifications={product.specifications} />
    </>
  );
}
