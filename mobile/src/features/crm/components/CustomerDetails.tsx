import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';
import { joinDetails } from '@/localization';

import type { CustomerRead } from '../api/crmApi';
import { useCrmText } from '../hooks/useCrmText';
import { ReachList } from './ReachList';
import { SatisfactionCard } from './SatisfactionCard';

/** A customer's details: how to reach it, what goes on its papers, and how satisfied it is. */
export function CustomerDetails({ customer }: { customer: CustomerRead }) {
  const { t } = useTranslation();
  const text = useCrmText();
  const place = joinDetails([customer.address, customer.city, customer.country_code]);
  return (
    <>
      <ReachList who={customer} title={t('crm.customers.reach')} />
      <AppCard>
        <DetailRow label={t('crm.customers.fields.segment')} value={text.named(customer.segment)} />
        <DetailRow label={t('crm.customers.fields.owner')} value={customer.owner?.display_name} />
        <DetailRow label={t('crm.customers.fields.address')} value={place} />
        <DetailRow
          label={t('crm.customers.fields.taxNo')}
          value={customer.tax_registration_no}
          ltr
        />
        <DetailRow
          label={t('crm.customers.fields.commercialNo')}
          value={customer.commercial_registration_no}
          ltr
        />
        {customer.currency_code && (
          <DetailRow label={t('crm.customers.fields.currency')} value={customer.currency_code} />
        )}
      </AppCard>
      {customer.notes ? (
        <AppCard title={t('crm.customers.fields.notes')}>
          <AppText>{customer.notes}</AppText>
        </AppCard>
      ) : null}
      <SatisfactionCard customer={customer} />
    </>
  );
}
