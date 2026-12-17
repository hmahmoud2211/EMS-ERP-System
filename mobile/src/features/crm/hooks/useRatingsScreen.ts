import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type RatingRead, ratingsApi } from '../api/crmApi';
import { customers, useRatingsQuery, VIEW } from './useCrmQueries';

/** What a customer answered when it was asked how satisfied it is. An answer doesn't change: one
 * entered by mistake is deleted. */
export function useRatingsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const { customerId = '' } = useLocalSearchParams<{ customerId: string }>();
  const allowed = can(VIEW);
  const customer = customers.useOne(customerId, allowed).data;
  const changes = customer?.can_update ?? false;
  const action = useRecordAction(
    (ratingId: string) => ratingsApi(customerId).remove(ratingId),
    [customers.keys.all],
  );
  const date = (rating: RatingRead) => format.calendarDate(rating.rated_on);
  return {
    allowed,
    query: useRatingsQuery(customerId, allowed),
    row: (rating: RatingRead) => ({
      title: t('crm.ratings.score', { score: format.number(rating.score) }),
      subtitle: joinDetails([date(rating), rating.contact?.name]),
      comment: rating.comment,
      remove: changes
        ? () =>
            void action.run({
              send: rating.id,
              confirm: {
                title: t('crm.ratings.deleteTitle', { date: date(rating) }),
                message: t('crm.ratings.deleteMessage'),
                confirmLabel: t('actions.delete'),
                destructive: true,
              },
              done: t('records.done.deleted'),
            })
        : null,
    }),
    create: changes
      ? {
          label: t('crm.ratings.new'),
          onPress: () =>
            router.push({ pathname: ROUTES.newCustomerRating, params: { customerId } }),
        }
      : null,
  };
}
export type RatingText = ReturnType<ReturnType<typeof useRatingsScreen>['row']>;
