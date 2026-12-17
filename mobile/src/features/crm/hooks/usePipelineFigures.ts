import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters } from '@/localization';

import { usePipelineQuery } from './useCrmQueries';
import { useCrmText } from './useCrmText';

/** What is open in the pipeline, and how it spreads over the stages. The API counts. */
export function usePipelineFigures(enabled = true) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useCrmText();
  const query = usePipelineQuery(enabled);
  const ahead = query.data?.open;
  const open = (query.data?.stages ?? []).filter(({ stage }) => stage.outcome === 'open');
  const most = Math.max(...open.map(({ count }) => count), 1);
  return {
    query,
    count: format.number(ahead?.count ?? 0),
    /** What they are worth, one sum for each currency. */
    worth: text.sums(ahead?.values ?? []) || null,
    /** The same, each counted as far as it is likely. */
    expected: text.sums(ahead?.weighted ?? []) || null,
    stages: open.map(({ stage, count, values }) => {
      const title = text.named(stage) ?? '';
      const worth = text.sums(values);
      return {
        key: stage.id,
        title,
        count: format.number(count),
        worth,
        share: count / most,
        said: joinDetails([t('crm.pipeline.inStage', { stage: title }), format.number(count)]),
      };
    }),
  };
}
