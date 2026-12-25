import { useRef } from 'react';
import type { UseFormReturn } from 'react-hook-form';

import type { RecordOption } from '@/api';
import { itemOf, type ProductListItem, usePurchasedSources } from '@/features/inventory';
import { joinDetails, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LineValues } from '../schemas/salesSchemas';

/** The products that a line may name (D-174), for whoever sees the catalogue. */
export function useCatalogueSource() {
  const { can, moduleOn } = usePermissions();
  const { products } = usePurchasedSources();
  return moduleOn('inventory') && can('inventory.view') ? products : null;
}

/** Choosing a product writes its name and its unit on the line, over nothing that was typed: what
 * the customer reads is the author's. The price and the cost are never guessed. */
export function useFillIn({ getValues, setValue }: UseFormReturn<LineValues>) {
  const name = useLocalizedName();
  const filled = useRef({ description: '', unit: '' });
  return (option: RecordOption | null) => {
    const product = itemOf<ProductListItem>(option);
    if (!product) return;
    const next = {
      description: joinDetails([
        name(product.name_en, product.name_ar),
        product.brand,
        product.model_number,
      ]),
      unit: product.unit.code,
    };
    for (const field of ['description', 'unit'] as const) {
      const now = getValues(field);
      if (now !== '' && now !== filled.current[field]) continue;
      setValue(field, next[field], { shouldDirty: true, shouldValidate: true });
      filled.current[field] = next[field];
    }
  };
}
