import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppText,
  EmptyState,
  ListGroup,
  NoticeCard,
  QueryState,
  ReasonSheet,
  ScreenContainer,
  SectionHeader,
} from '@/components';

import { AskedSupplierRow } from '../components/AskedSupplierRow';
import { ComparedLine } from '../components/ComparedLine';
import { OfferCard } from '../components/OfferCard';
import { SelectionCard } from '../components/SelectionCard';
import { useCompareQuotationsScreen } from '../hooks/useCompareQuotationsScreen';

/** The suppliers' quotations side by side, to select one of. */
export function CompareQuotationsScreen() {
  const { t } = useTranslation();
  const { allowed, query, comparison, intro, noRate, offers, line, without, sheet } =
    useCompareQuotationsScreen();
  const title = t('procurement.compare.title');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!comparison || offers.length === 0) {
    return (
      <ScreenContainer title={title}>
        {comparison ? (
          <EmptyState
            title={t('procurement.compare.empty')}
            message={t('procurement.compare.emptyMessage')}
            icon="compare-horizontal"
          />
        ) : (
          <QueryState query={query} />
        )}
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{intro}</AppText>
      <SelectionCard comparison={comparison} />
      {noRate && <NoticeCard title={t('procurement.compare.noRateTitle')} message={noRate} />}
      {offers.map((offer) => (
        <OfferCard key={offer.id} {...offer} />
      ))}
      <SectionHeader title={t('procurement.compare.byLine')} />
      {comparison.lines.map((each) => (
        <ComparedLine key={each.id} {...line(each)} />
      ))}
      {without.length > 0 && (
        <ListGroup title={t('procurement.compare.without')}>
          {without.map(({ id, ...asked }) => (
            <AskedSupplierRow key={id} {...asked} />
          ))}
        </ListGroup>
      )}
      <ReasonSheet {...sheet} />
    </ScreenContainer>
  );
}
