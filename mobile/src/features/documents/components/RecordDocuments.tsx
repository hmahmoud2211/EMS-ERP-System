import { useTranslation } from 'react-i18next';

import { RelatedGroup } from '@/components';

import { type LinkedRecord, useRecordDocuments } from '../hooks/useRecordDocuments';
import { DocumentRow } from './DocumentRow';

export interface RecordDocumentsProps {
  record: LinkedRecord;
}

/** The documents of another module's record, on its page, such as a customer's (D-125). Nothing
 * shows while the organization doesn't use documents. */
export function RecordDocuments({ record }: RecordDocumentsProps) {
  const { t } = useTranslation();
  const { shown, query, add, open, removal } = useRecordDocuments(record);
  if (!shown) return null;
  return (
    <RelatedGroup
      title={t('documents.records.title')}
      query={query}
      empty={t('documents.records.none')}
      add={add}
      renderItem={(link) => (
        <DocumentRow document={link.document} onPress={() => open(link)} swipe={removal(link)} />
      )}
    />
  );
}
