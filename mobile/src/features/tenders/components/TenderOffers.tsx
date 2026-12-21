import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails } from '@/localization';

import type { TenderRead } from '../api/tendersApi';
import { useTenderText } from '../hooks/useTenderText';

export interface TenderOffersProps {
  tender: TenderRead;
  /** The title of the document chosen as the technical offer, once the user's list has it. */
  technicalTitle: string | null;
  onQuotation: (() => void) | null;
  /** Choosing them, while the tender is open and the user may change it. */
  onChoose: (() => void) | null;
}

/** The technical and commercial offers the tender asks for, and the quotation's revision that
 * was handed in. */
export function TenderOffers({ tender, technicalTitle, onQuotation, onChoose }: TenderOffersProps) {
  const { t } = useTranslation();
  const text = useTenderText();
  const status = useLifecycleLabel();
  const offer = tender.commercial_offer;
  const missing = t('tenders.offers.missing');
  return (
    <ListGroup title={t('tenders.offers.title')}>
      {tender.needs_technical_offer && (
        <ListItem
          title={t('tenders.offers.technical')}
          subtitle={technicalTitle ?? (tender.technical_link_id ? undefined : missing)}
          icon="file-sign"
        />
      )}
      {(tender.needs_commercial_offer || offer) && (
        <ListItem
          title={t('tenders.offers.commercial')}
          subtitle={offer ? joinDetails([offer.number, status(offer.status)]) : missing}
          meta={
            tender.submitted_revision_no
              ? t('tenders.offers.handedIn', { no: tender.submitted_revision_no })
              : undefined
          }
          value={offer ? (text.money(offer.total) ?? undefined) : undefined}
          icon="file-document-outline"
          onPress={offer ? (onQuotation ?? undefined) : undefined}
        />
      )}
      {onChoose && (
        <ListItem title={t('tenders.offers.choose')} icon="pencil-outline" onPress={onChoose} />
      )}
    </ListGroup>
  );
}
