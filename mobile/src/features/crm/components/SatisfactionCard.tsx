import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';

import type { CustomerRead } from '../api/crmApi';

/** How satisfied a customer is over everything it was asked, and the way to its answers. */
export function SatisfactionCard({ customer }: { customer: CustomerRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { satisfaction } = customer;
  return (
    <ListGroup title={t('crm.ratings.title')}>
      <ListItem
        icon="star-outline"
        title={
          satisfaction
            ? t('crm.ratings.average', { score: format.decimal(satisfaction.average) })
            : t('crm.ratings.none')
        }
        subtitle={
          satisfaction
            ? t('crm.ratings.count', { count: format.number(satisfaction.count) })
            : undefined
        }
        onPress={() =>
          router.push({ pathname: ROUTES.customerRatings, params: { customerId: customer.id } })
        }
      />
    </ListGroup>
  );
}
