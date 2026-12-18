import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem, type SwipeAction } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { DocumentListItem } from '../api/documentsApi';

export interface DocumentRowProps {
  document: DocumentListItem;
  onPress: () => void;
  /** One quick action behind it, such as removing it from a record. */
  swipe?: SwipeAction;
}

/** A document in a list: its title, number, and kind, then its level and when it expires. */
export function DocumentRow({ document, onPress, swipe }: DocumentRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const status = useLifecycleLabel();
  const { category, confidentiality, expires_on: expires } = document;
  const subtitle = joinDetails([
    document.number,
    category && name(category.name_en, category.name_ar),
  ]);
  const meta = joinDetails([
    confidentiality !== 'internal' && t(`documents.levels.${confidentiality}`),
    expires && t('documents.expires', { date: format.calendarDate(expires) }),
  ]);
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
      swipe={swipe}
    />
  );
}
