import { useTranslation } from 'react-i18next';

import { IconButton, ListItem } from '@/components';

import type { RatingText } from '../hooks/useRatingsScreen';

/** One answer of a customer: the score, when, by whom, and what was said. */
export function RatingRow({ item }: { item: RatingText }) {
  const { t } = useTranslation();
  return (
    <ListItem
      title={item.title}
      subtitle={item.subtitle}
      meta={item.comment ?? undefined}
      trailing={
        item.remove && (
          <IconButton
            icon="delete-outline"
            label={t('crm.ratings.delete', { rating: `${item.title}, ${item.subtitle}` })}
            onPress={item.remove}
          />
        )
      }
    />
  );
}
