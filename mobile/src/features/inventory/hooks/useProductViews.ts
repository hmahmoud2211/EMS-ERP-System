import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ProductKind } from '../api/catalogueApi';

/** The chips over the products: one for each kind, then those out of use. */
export function useProductViews(kinds: readonly ProductKind[]) {
  const { t } = useTranslation();
  const [chosen, setChosen] = useState<ProductKind | 'inactive' | null>(null);
  return {
    filter: {
      label: t('inventory.products.show'),
      options: [
        ...kinds.map((value) => ({ value, label: t(`inventory.products.kindsOf.${value}`) })),
        { value: 'inactive' as const, label: t('records.status.inactive') },
      ],
      value: chosen,
      onChange: setChosen,
    },
    filters: chosen === null ? {} : chosen === 'inactive' ? { status: chosen } : { kind: chosen },
    filtered: chosen !== null,
    clear: () => setChosen(null),
  };
}
