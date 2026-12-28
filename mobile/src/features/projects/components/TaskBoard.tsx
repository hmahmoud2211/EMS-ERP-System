import { Board, ChoiceSheet } from '@/components';

import { useTaskBoard } from '../hooks/useTaskBoard';
import { TaskColumn } from './TaskColumn';

export interface TaskBoardProps {
  projectId: string;
  /** Whether the user plans the project, and so moves any of its tasks. */
  plans: boolean;
  /** Opens all the tasks of a status. */
  showStatus: (status: string) => void;
}

/** A project's tasks in columns by status. A card moves by its button, so a screen reader and one
 * hand can do it too. */
export function TaskBoard({ projectId, plans, showStatus }: TaskBoardProps) {
  const { columns, onMove, sheet } = useTaskBoard(projectId, plans);
  return (
    <>
      <Board
        columns={columns.map(({ status, query, heading }) => ({
          ...heading,
          body: <TaskColumn query={query} onMove={onMove} showAll={() => showStatus(status)} />,
        }))}
      />
      <ChoiceSheet {...sheet} />
    </>
  );
}
