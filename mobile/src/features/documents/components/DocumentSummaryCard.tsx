import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import type { DocumentRead } from '../api/documentsApi';

/** What a document is, where it is kept and for how long, and who may read it. */
export function DocumentSummaryCard({ document }: { document: DocumentRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { category, folder, retention_policy: policy, retained_until: until } = document;
  return (
    <AppCard>
      <LifecycleBadge status={document.status} />
      {document.description ? <AppText>{document.description}</AppText> : null}
      <DetailRow label={t('documents.fields.number')} value={document.number} ltr />
      <DetailRow
        label={t('documents.fields.category')}
        value={category && name(category.name_en, category.name_ar)}
      />
      <DetailRow label={t('documents.fields.folder')} value={folder?.name} />
      <DetailRow
        label={t('documents.fields.level')}
        value={t(`documents.levels.${document.effective_confidentiality}`)}
      />
      <DetailRow label={t('documents.fields.owner')} value={document.owner?.display_name} />
      {document.tags.length > 0 && (
        <DetailRow
          label={t('documents.fields.tags')}
          value={document.tags.join(t('app.listSeparator'))}
        />
      )}
      {document.expires_on && (
        <DetailRow
          label={t('documents.fields.expires')}
          value={format.calendarDate(document.expires_on)}
        />
      )}
      {policy && (
        <DetailRow
          label={t('documents.fields.retention')}
          value={[name(policy.name_en, policy.name_ar), until && format.date(until)]
            .filter(Boolean)
            .join(' · ')}
        />
      )}
      <DetailRow
        label={t('documents.fields.updated')}
        value={format.dateTime(document.updated_at)}
      />
    </AppCard>
  );
}
