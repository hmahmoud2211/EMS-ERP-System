import { useTranslation } from 'react-i18next';

import { AppCard, AppText, FileRow, ListGroup } from '@/components';

import type { OwnOrder } from '../api/servicesApi';

export interface OrderOutcomeProps {
  order: Pick<OwnOrder, 'note' | 'files'>;
}

/** What came of an order: the note of whoever did it, or said no, and the files. */
export function OrderOutcome({ order }: OrderOutcomeProps) {
  const { t } = useTranslation();
  return (
    <>
      {order.note && (
        <AppCard title={t('employeeServices.fields.note')}>
          <AppText>{order.note}</AppText>
        </AppCard>
      )}
      {order.files.length > 0 && (
        <ListGroup title={t('employeeServices.fields.files')}>
          {order.files.map((file) => (
            <FileRow key={file.id} file={file} />
          ))}
        </ListGroup>
      )}
    </>
  );
}
