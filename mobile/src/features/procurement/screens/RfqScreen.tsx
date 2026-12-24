import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppText,
  ChoiceSheet,
  ListGroup,
  ListItem,
  QueryState,
  ReasonSheet,
  ScreenContainer,
  SectionHeader,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { AskedSupplierRow } from '../components/AskedSupplierRow';
import { RfqCard } from '../components/RfqCard';
import { RFQ } from '../constants/procurement';
import { useRfqScreen } from '../hooks/useRfqScreen';

/** A request for quotation: what suppliers are asked for, and who answered. */
export function RfqScreen() {
  const { t } = useTranslation();
  const { allowed, query, rfq, line, suppliers, actions } = useRfqScreen();
  const title = rfq?.number ?? t('procurement.rfqs.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!rfq) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <RfqCard rfq={rfq} />
      <SectionHeader
        title={t('procurement.rfqs.suppliers')}
        action={
          suppliers.ask
            ? {
                label: t('actions.add'),
                accessibilityLabel: t('procurement.rfqs.ask.title'),
                onPress: suppliers.ask,
              }
            : undefined
        }
      />
      {rfq.suppliers.length === 0 ? (
        <AppText tone="secondary">{t('procurement.rfqs.noSuppliers')}</AppText>
      ) : (
        <ListGroup>
          {rfq.suppliers.map((asked) => (
            <AskedSupplierRow key={asked.id} {...suppliers.row(asked)} />
          ))}
        </ListGroup>
      )}
      <ActionList title={t('actions.title')} items={actions.items} />
      <ListGroup title={t('procurement.rfqs.fields.lines')}>
        {rfq.lines.map((each) => (
          <ListItem key={each.id} {...line(each)} />
        ))}
      </ListGroup>
      <RecordDocuments record={{ type: RFQ, id: rfq.id, canChange: rfq.can_manage }} />
      <ChoiceSheet {...suppliers.choice} />
      <ReasonSheet {...suppliers.decline} />
      <ReasonSheet {...actions.cancel} />
    </ScreenContainer>
  );
}
