import { router, useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';

import { type ProductRead, productsApi } from '../api/catalogueApi';
import { PRODUCT_KINDS, TRACKINGS } from '../constants/products';
import { createProductSchema, type ProductValues } from '../schemas/productSchema';
import { EMPTY_PRODUCT, toProductBody, toProductValues } from '../utils/productValues';
import { MANAGE, products, useCatalogueSources } from './useCatalogueQueries';

const FIELDS = Object.keys(EMPTY_PRODUCT) as (keyof ProductValues)[];

/** A new product opens in the form's place; an edited one is under it already. */
function afterSave(product: ProductRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.product, params: { productId: product.id } });
}

/** A new product, with the barcode that the scanner didn't find if it comes from there, or one's
 * details. */
export function useProductFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { barcode = '' } = useLocalSearchParams<{ barcode?: string }>();
  const sources = useCatalogueSources();
  const { form, record, screen } = useRecordForm({
    param: 'productId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: products.useOne,
    send: { create: productsApi.create, update: productsApi.update },
    refresh: [products.keys.all],
    schema: createProductSchema,
    empty: { ...EMPTY_PRODUCT, barcode },
    toValues: toProductValues,
    toBody: toProductBody,
    apiFields: FIELDS,
    titles: {
      create: 'inventory.products.new',
      update: 'inventory.products.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control } = form;
  const kind = useWatch({ control, name: 'kind' });
  const label = (entry: Pick<ProductRead, 'name_en' | 'name_ar'> | null | undefined) =>
    entry ? name(entry.name_en, entry.name_ar) : null;
  return {
    screen,
    control,
    fields: {
      control,
      kinds: PRODUCT_KINDS.map((value) => ({
        value,
        label: t(`inventory.products.kinds.${value}`),
      })),
      /** Null for a service, which is never in stock. */
      trackings:
        kind === 'service'
          ? null
          : TRACKINGS.map((value) => ({
              value,
              label: t(`inventory.products.trackings.${value}`),
              description: t(`inventory.products.trackingHelpers.${value}`),
            })),
      sources,
      labels: {
        category: label(record?.category),
        unit: label(record?.unit),
        manufacturer: label(record?.manufacturer),
      },
    },
  };
}
export type ProductFieldsProps = ReturnType<typeof useProductFormScreen>['fields'];
