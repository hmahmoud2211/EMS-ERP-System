import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, isNotFound, queryClient } from '@/api';
import { useToast } from '@/components';
import { isolateLtr } from '@/localization';
import { haptics } from '@/utils/haptics';

import { type ProductRead, productsApi } from '../api/catalogueApi';
import { products } from './useCatalogueQueries';

/** Finds the product that a scanned barcode is on, for a form that then fills it in. */
export function useProductScan(onFound: (product: ProductRead) => void) {
  const { t } = useTranslation();
  const toast = useToast();
  const [looking, setLooking] = useState(false);
  const find = async (code: string) => {
    setLooking(true);
    try {
      const product = await queryClient.fetchQuery({
        queryKey: [...products.keys.all, 'barcode', code],
        queryFn: ({ signal }) => productsApi.byBarcode(code, signal),
      });
      haptics.success();
      onFound(product);
    } catch (error) {
      toast(
        isNotFound(error)
          ? t('inventory.scan.missingMessage', { code: isolateLtr(code) })
          : apiErrorMessage(error, t),
      );
    } finally {
      setLooking(false);
    }
  };
  return { looking, find: (code: string) => void find(code) };
}
