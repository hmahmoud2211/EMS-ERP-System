import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useFormatters, useLocalizedName } from '@/localization';

import type { DocumentListItem } from '../api/documentsApi';

export interface DocumentRowProps {
  document: DocumentListItem;
  onPress: () => void;
}

/** A document in a list: its title, number, and kind, then its level and when it expires. */
export function DocumentRow({ document, onPress }: DocumentRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const status = useLifecycleLabel();
  const { category, confidentiality, expires_on: expires } = document;
  const subtitle = [document.number, category && name(category.name_en, category.name_ar)]
    .filter(Boolean)
    .join(' · ');
  const meta = [
    confidentiality !== 'internal' && t(`documents.levels.${confidentiality}`),
    expires && t('documents.expires', { date: format.calendarDate(expires) }),
  ]
    .filter(Boolean)
    .join(' · ');
  return (
    <ListItem
      title={document.title}
      subtitle={subtitle}
      meta={meta}
      icon="file-document-outline"
      trailing={<LifecycleBadge status={document.status} />}
      accessibilityLabel={[document.title, subtitle, meta, status(document.status)]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
