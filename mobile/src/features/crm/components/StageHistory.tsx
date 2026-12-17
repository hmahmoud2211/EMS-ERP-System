import { useTranslation } from 'react-i18next';

import { ActivityItem, AppCard, QueryState } from '@/components';
import { useMomentText } from '@/hooks/useMomentText';
import { joinDetails } from '@/localization';

import { useStepsQuery } from '../hooks/useCrmQueries';
import { useCrmText } from '../hooks/useCrmText';
import { OUTCOME_LOOKS } from '../utils/looks';

/** The way of an opportunity through the pipeline, the last step first: who moved it, and why. */
export function StageHistory({ opportunityId }: { opportunityId: string }) {
  const { t } = useTranslation();
  const text = useCrmText();
  const moment = useMomentText();
  const query = useStepsQuery(opportunityId, true);
  const steps = query.data;
  return (
    <AppCard title={t('crm.opportunities.history')}>
      {!steps && <QueryState query={query} />}
      {steps?.map((step, index) => (
        <ActivityItem
          key={step.id}
          title={text.named(step.to_stage) ?? ''}
          detail={joinDetails([
            step.from_stage &&
              t('crm.opportunities.from', { stage: text.named(step.from_stage) ?? '' }),
            step.note,
          ])}
          when={joinDetails([moment(step.created_at), step.created_by?.display_name])}
          {...OUTCOME_LOOKS[step.to_stage.outcome]}
          last={index === steps.length - 1}
        />
      ))}
    </AppCard>
  );
}
