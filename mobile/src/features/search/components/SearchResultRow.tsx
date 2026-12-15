import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';
import { joinDetails, useFormatters } from '@/localization';
import { appLinkRoute } from '@/navigation/appLinks';

import type { SearchResult } from '../api/searchApi';
import { isRecordKind, RECORD_KINDS } from '../utils/recordKinds';

/** One match: what it is, and the way to it. A link this app doesn't know opens nothing. */
export function SearchResultRow({ result }: { result: SearchResult }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { entity_type: type, title, subtitle, starts_at: startsAt } = result;
  const known = isRecordKind(type);
  const details = joinDetails([subtitle, startsAt && format.dateTime(startsAt)]);
  const route = appLinkRoute(result.link);
  return (
    <ListItem
      title={title}
      subtitle={details || undefined}
      icon={known ? RECORD_KINDS[type].icon : 'file-outline'}
      accessibilityLabel={[title, details, known && t(`search.kinds.${type}`)]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={route ? () => router.push(route) : undefined}
    />
  );
}
