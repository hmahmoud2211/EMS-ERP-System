import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { productsApi } from '../api/catalogueApi';
import { products, VIEW } from './useCatalogueQueries';

/** One product (D-161). Whether the user may change it is the API's to say. */
export function useProductScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { productId = '' } = useLocalSearchParams<{ productId: string }>();
  const allowed = can(VIEW);
  const query = products.useOne(productId, allowed);
  const product = query.data;
  const title = product ? name(product.name_en, product.name_ar) : t('inventory.products.one');
  const changeable = product?.can_manage ?? false;
  const status = useStatusActions({
    api: productsApi,
    refresh: products.keys.all,
    record: product,
    name: title,
    allowed: changeable,
    deletable: true,
    onDeleted: () => goBack(ROUTES.products),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () => router.push({ pathname: ROUTES.editProduct, params: { productId } }),
  };
  return { allowed, query, product, title, actions: changeable ? [edit, ...status] : [] };
}
