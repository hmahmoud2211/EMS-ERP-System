import { StatusBadge } from '@/components';

import type { StageSummary } from '../api/setUpApi';
import { useCrmText } from '../hooks/useCrmText';
import { OUTCOME_LOOKS } from '../utils/looks';

/** Where an opportunity stands: its stage's own name, in the colour of what the stage means. */
export function StageBadge({ stage }: { stage: StageSummary }) {
  const text = useCrmText();
  return <StatusBadge label={text.named(stage) ?? ''} {...OUTCOME_LOOKS[stage.outcome]} />;
}
