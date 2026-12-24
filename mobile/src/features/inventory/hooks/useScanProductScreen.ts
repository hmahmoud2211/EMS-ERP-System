import { router, useFocusEffect, useIsFocused } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { isNotFound } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';
import { haptics } from '@/utils/haptics';

import { MANAGE, useBarcodeQuery, VIEW } from './useCatalogueQueries';

/**
 * Finds a product by its barcode, read or typed. The one found opens over the scanner, which is
 * ready for the next as soon as the user is back.
 */
export function useScanProductScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const focused = useIsFocused();
  const [code, setCode] = useState('');
  const query = useBarcodeQuery(code, allowed);
  const found = query.data?.id;
  useEffect(() => {
    if (!found) return;
    haptics.success();
    router.push({ pathname: ROUTES.product, params: { productId: found } });
  }, [found]);
  const again = useCallback(() => setCode(''), []);
  // Leaving for the product, or to add one, ends this search.
  useFocusEffect(useCallback(() => again, [again]));
  return {
    allowed,
    find: setCode,
    /** Off while another screen is on top, so that the camera is too. */
    camera: focused && code === '',
    looking: code === '' ? null : query,
    missing: isNotFound(query.error) ? code : null,
    again,
    add: can(MANAGE)
      ? {
          label: t('inventory.scan.add'),
          onPress: () => router.push({ pathname: ROUTES.newProduct, params: { barcode: code } }),
        }
      : undefined,
  };
}
