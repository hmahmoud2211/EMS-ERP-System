import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ActivityItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import { useActivityText } from '../hooks/useActivityText';
import { activities, PLAN } from '../hooks/useCrmQueries';
import { RelatedGroup } from './RelatedGroup';

export type ActivitiesOf = { customerId: string } | { leadId: string } | { opportunityId: string };

const filtersOf = (record: ActivitiesOf) =>
  'customerId' in record
    ? { customer_id: record.customerId }
    : 'leadId' in record
      ? { lead_id: record.leadId }
      : { opportunity_id: record.opportunityId };

export interface RecordActivitiesProps {
  record: ActivitiesOf;
  /** Their names say more than the record's own page does, such as which opportunity it was. */
  names?: boolean;
}

/** What was said and planned with a customer, about a lead, or about an opportunity: what is
 * ahead first, then the latest. */
export function RecordActivities({ record, names = false }: RecordActivitiesProps) {
  const { t } = useTranslation();
  const describe = useActivityText();
  const { can } = usePermissions();
  const query = activities.useList('', true, filtersOf(record));
  return (
    <RelatedGroup
      title={t('crm.activities.title')}
      query={query}
      empty={t('crm.activities.none')}
      add={
        can(PLAN) && {
          label: t('crm.activities.new'),
          onPress: () => router.push({ pathname: ROUTES.newCrmActivity, params: record }),
        }
      }
      timeline
      renderItem={(activity, last) => {
        const { title, kind, when, icon, tone, with: about } = describe(activity);
        return (
          <ActivityItem
            title={title}
            detail={joinDetails([kind, names && about, activity.result])}
            when={when}
            icon={icon}
            tone={tone}
            last={last}
            onPress={() =>
              router.push({ pathname: ROUTES.crmActivity, params: { activityId: activity.id } })
            }
          />
        );
      }}
    />
  );
}
