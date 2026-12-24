import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppTabs,
  IdentityHeader,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { SupplierBadge } from '../components/SupplierBadge';
import { SupplierContacts } from '../components/SupplierContacts';
import { SupplierDetails } from '../components/SupplierDetails';
import { SupplierEvaluations } from '../components/SupplierEvaluations';
import { SupplierPrices } from '../components/SupplierPrices';
import { SUPPLIER } from '../constants/procurement';
import { useSupplierScreen } from '../hooks/useSupplierScreen';

/** A supplier: its details and documents, the people to talk to, its prices, and how it does. */
export function SupplierScreen() {
  const { t } = useTranslation();
  const { allowed, query, supplier, title, tabs, actions, sheets } = useSupplierScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!supplier) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const [approve, refuse] = sheets;
  return (
    <ScreenContainer scroll scrollKey={tabs.value} title={title} named>
      <IdentityHeader name={title} detail={supplier.number}>
        <SupplierBadge
          approval={supplier.approval_status}
          inactive={supplier.status === 'inactive'}
        />
      </IdentityHeader>
      <AppTabs {...tabs} />
      {tabs.value === 'details' && (
        <>
          <SupplierDetails supplier={supplier} />
          <RecordDocuments
            record={{ type: SUPPLIER, id: supplier.id, canChange: supplier.can_manage }}
          />
          <ActionList title={t('actions.title')} items={actions} />
        </>
      )}
      {tabs.value === 'contacts' && <SupplierContacts supplier={supplier} />}
      {tabs.value === 'prices' && <SupplierPrices supplier={supplier} />}
      {tabs.value === 'performance' && <SupplierEvaluations supplier={supplier} />}
      <ReasonSheet {...approve} />
      <ReasonSheet {...refuse} />
    </ScreenContainer>
  );
}
