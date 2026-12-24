import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';
import { useLocalizedName } from '@/localization';

import type { SpecificationRead } from '../api/catalogueApi';
import { useSpecificationText } from '../hooks/useSpecificationText';

export interface SpecificationsCardProps {
  /** In their order; without any, nothing shows. */
  specifications: readonly SpecificationRead[];
}

/** What is known about a product, such as its range or its protection class. */
export function SpecificationsCard({ specifications }: SpecificationsCardProps) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useSpecificationText();
  if (specifications.length === 0) return null;
  return (
    <AppCard title={t('inventory.specifications.title')}>
      {specifications.map((specification) => (
        <DetailRow
          key={specification.id}
          label={name(specification.label_en, specification.label_ar)}
          value={text(specification)}
          ltr={specification.number_value !== null}
        />
      ))}
    </AppCard>
  );
}
