import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { SpecificationWrite } from '../api/catalogueApi';

/** A specification's value in the interface language, such as "0.075 %" or "Yes". */
export function useSpecificationText() {
  const { t } = useTranslation();
  const format = useFormatters();
  return useCallback(
    (specification: SpecificationWrite) => {
      const { text_value: text, number_value: number, yes_no_value: yes } = specification;
      if (number != null) {
        return [format.decimal(plainDecimal(number)), specification.number_unit]
          .filter(Boolean)
          .join(' ');
      }
      if (yes != null) return t(yes ? 'values.yes' : 'values.no');
      return text ?? '';
    },
    [t, format],
  );
}
