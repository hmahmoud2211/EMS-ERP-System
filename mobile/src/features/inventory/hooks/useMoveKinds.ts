import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { MoveKind } from '../api/stockApi';
import { MOVE_KINDS } from '../constants/stock';

/** The chips over operations and movements: one for each kind. */
export function useMoveKinds() {
  const { t } = useTranslation();
  const [kind, setKind] = useState<MoveKind | null>(null);
  return {
    filter: {
      label: t('inventory.products.show'),
      options: MOVE_KINDS.map((value) => ({
        value,
        label: t(`inventory.operations.kindsOf.${value}`),
      })),
      value: kind,
      onChange: setKind,
    },
    filters: kind ? { kind } : {},
    filtered: kind !== null,
    clear: () => setKind(null),
  };
}
