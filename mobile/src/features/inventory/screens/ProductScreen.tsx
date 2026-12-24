import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  IdentityHeader,
  QueryState,
  ScreenContainer,
  StatusBadge,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { ProductDetails } from '../components/ProductDetails';
import { ProductStock } from '../components/ProductStock';
import { PRODUCT_RECORD } from '../constants/products';
import { useProductScreen } from '../hooks/useProductScreen';

/** A product: its details, its specifications, what is in stock, and its documents, such as a
 * datasheet. */
export function ProductScreen() {
  const { t } = useTranslation();
  const { allowed, query, product, title, actions } = useProductScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!product) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <IdentityHeader name={title} detail={product.number}>
        <StatusBadge label={t(`inventory.products.kinds.${product.kind}`)} tone="info" />
        {product.status === 'inactive' && (
          <StatusBadge label={t('records.status.inactive')} tone="neutral" />
        )}
      </IdentityHeader>
      <ProductDetails product={product} />
      {product.kind !== 'service' && <ProductStock product={product} />}
      <RecordDocuments
        record={{ type: PRODUCT_RECORD, id: product.id, canChange: product.can_manage }}
      />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
