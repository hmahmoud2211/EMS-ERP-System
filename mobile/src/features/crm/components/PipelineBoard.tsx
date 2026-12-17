import type { ListFilters } from '@/api';
import { Board, ChoiceSheet, QueryState } from '@/components';

import { usePipelineBoard } from '../hooks/usePipelineBoard';
import { StageColumn } from './StageColumn';

export interface PipelineBoardProps {
  filters: ListFilters;
  /** Opens all of a stage's opportunities. */
  showStage: (stageId: string) => void;
}

/** The opportunities in columns by stage. A card moves by its button, so a screen reader and one
 * hand can do it too. */
export function PipelineBoard({ filters, showStage }: PipelineBoardProps) {
  const { query, columns, moveOf, sheet } = usePipelineBoard(filters);
  if (!query.data) return <QueryState query={query} />;
  return (
    <>
      <Board
        columns={columns.map(({ stage, holds, heading }) => ({
          ...heading,
          body: (
            <StageColumn
              stage={stage}
              holds={holds}
              filters={filters}
              moveOf={moveOf}
              showAll={() => showStage(stage.id)}
            />
          ),
        }))}
      />
      <ChoiceSheet {...sheet} />
    </>
  );
}
