import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { PurchaseOrderRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** What an order was before it was opened for changes, the last one first. */
export function OrderRevisions({ revisions }: Pick<PurchaseOrderRead, 'revisions'>) {
  const { t } = useTranslation();
  const text = useProcurementText();
  if (revisions.length === 0) return null;
  return (
    <ListGroup title={t('procurement.orders.revisions')}>
      {revisions.map((revision) => (
        <ListItem
          key={revision.revision_no}
          title={t('procurement.orders.revision', { number: text.number(revision.revision_no) })}
          subtitle={revision.reason}
          meta={joinDetails([text.moment(revision.created_at), revision.changed_by?.display_name])}
          value={text.money(revision.total)}
        />
      ))}
    </ListGroup>
  );
}
