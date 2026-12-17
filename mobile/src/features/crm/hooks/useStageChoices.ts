import { useMemo } from 'react';

import { OUTCOME_LOOKS } from '../utils/looks';
import { useCrmText } from './useCrmText';
import { useStagesQuery } from './useSetUpQueries';

/** The stages in use in their order, to choose one from. */
export function useStageChoices(enabled = true) {
  const text = useCrmText();
  const { data } = useStagesQuery(enabled);
  return useMemo(
    () =>
      (data ?? [])
        .filter(({ active }) => active)
        .map((stage) => ({
          value: stage.id,
          label: text.named(stage) ?? '',
          icon: OUTCOME_LOOKS[stage.outcome].icon,
          outcome: stage.outcome,
        })),
    [data, text],
  );
}
export type StageChoice = ReturnType<typeof useStageChoices>[number];
