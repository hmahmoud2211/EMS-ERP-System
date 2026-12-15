import { useTranslation } from 'react-i18next';

import { FileRow, ListGroup } from '@/components';
import { useFormatters } from '@/localization';

import type { DocumentRead, DocumentVersion } from '../api/documentsApi';

export interface DocumentVersionsProps {
  document: DocumentRead;
  /** Every version, the newest first; only the current file shows until they load. */
  versions: readonly DocumentVersion[] | undefined;
}

/** A document's files, the current version first; each opens, and the API records it. */
export function DocumentVersions({ document, versions }: DocumentVersionsProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  if (!versions) {
    return (
      <ListGroup title={t('documents.versions')}>
        <FileRow file={document.file} />
      </ListGroup>
    );
  }
  return (
    <ListGroup title={t('documents.versions')}>
      {versions.map((version) => (
        <FileRow
          key={version.version_no}
          file={version.file}
          caption={[
            t('documents.version', { number: format.number(version.version_no) }),
            version.created_by?.display_name,
            format.date(version.created_at),
            version.approved_at && t('lifecycle.approved'),
          ]
            .filter(Boolean)
            .join(' · ')}
          note={version.change_note}
        />
      ))}
    </ListGroup>
  );
}
