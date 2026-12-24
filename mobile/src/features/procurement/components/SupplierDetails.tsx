import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, ReachList } from '@/components';
import { joinDetails } from '@/localization';

import type { SupplierRead } from '../api/suppliersApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** A supplier's details: how to reach it, its terms, what goes on its papers, and who decided on
 * the approved list. */
export function SupplierDetails({ supplier }: { supplier: SupplierRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  return (
    <>
      <ReachList who={supplier} title={t('procurement.suppliers.reach')} />
      <AppCard title={t('procurement.suppliers.terms')}>
        <DetailRow
          label={t('procurement.suppliers.fields.within')}
          value={text.days(supplier.payment_terms_days)}
        />
        {supplier.payment_terms_note && (
          <DetailRow
            label={t('procurement.suppliers.fields.paymentNote')}
            value={supplier.payment_terms_note}
          />
        )}
        <DetailRow
          label={t('procurement.suppliers.fields.delivers')}
          value={text.days(supplier.lead_time_days)}
        />
        <DetailRow
          label={t('procurement.suppliers.fields.currency')}
          value={supplier.currency_code}
          ltr
        />
      </AppCard>
      <AppCard title={t('procurement.suppliers.papers')}>
        <DetailRow
          label={t('procurement.suppliers.fields.address')}
          value={joinDetails([supplier.address, supplier.city, supplier.country_code])}
        />
        <DetailRow
          label={t('procurement.suppliers.fields.taxNo')}
          value={supplier.tax_registration_no}
          ltr
        />
        <DetailRow
          label={t('procurement.suppliers.fields.commercialNo')}
          value={supplier.commercial_registration_no}
          ltr
        />
      </AppCard>
      {supplier.approval_decided_at && (
        <AppCard title={t('procurement.suppliers.decision')}>
          <DetailRow
            label={t('procurement.suppliers.decidedBy')}
            value={supplier.approval_decided_by?.display_name}
          />
          <DetailRow
            label={t('procurement.suppliers.decidedAt')}
            value={text.moment(supplier.approval_decided_at)}
          />
          {supplier.approval_note && (
            <DetailRow
              label={t('procurement.suppliers.decisionNote')}
              value={supplier.approval_note}
            />
          )}
        </AppCard>
      )}
      {supplier.notes ? (
        <AppCard title={t('procurement.suppliers.fields.notes')}>
          <AppText>{supplier.notes}</AppText>
        </AppCard>
      ) : null}
    </>
  );
}
