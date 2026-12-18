import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { RevisionRead } from '../api/salesApi';

/** What a revision says besides its prices: how it is paid and delivered, and what it covers. */
export function RevisionTerms({ revision }: { revision: RevisionRead }) {
  const { t } = useTranslation();
  const terms = [
    { key: 'payment', label: t('sales.fields.paymentTerms'), value: revision.payment_terms },
    { key: 'delivery', label: t('sales.fields.deliveryTerms'), value: revision.delivery_terms },
    { key: 'notes', label: t('sales.fields.notes'), value: revision.notes },
  ].filter(({ value }) => Boolean(value));
  if (terms.length === 0) return null;
  return (
    <AppCard title={t('sales.terms.title')}>
      {terms.map(({ key, label, value }) => (
        <DetailRow key={key} label={label} value={value} />
      ))}
    </AppCard>
  );
}
