import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { RatingRow } from '../components/RatingRow';
import { useRatingsScreen } from '../hooks/useRatingsScreen';

/** How satisfied a customer said it is, each time that it was asked. */
export function RatingsScreen() {
  const { t } = useTranslation();
  const { allowed, query, row, create } = useRatingsScreen();
  return (
    <ListScreen
      title={t('crm.ratings.title')}
      allowed={allowed}
      query={query}
      keyExtractor={(rating) => rating.id}
      renderItem={(rating) => <RatingRow item={row(rating)} />}
      empty={{ title: t('crm.ratings.none'), icon: 'star-outline' }}
      create={create}
      twoLine
    />
  );
}
