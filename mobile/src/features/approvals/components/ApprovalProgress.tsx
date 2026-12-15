import type { ApprovalRead } from '../api/approvalsApi';
import { ApprovalHistory } from './ApprovalHistory';
import { ApprovalSteps } from './ApprovalSteps';

export interface ApprovalProgressProps {
  /** The record's approval (`useApprovalQuery`); nothing shows for someone who may not read it. */
  approval: ApprovalRead | undefined;
}

/** Who decides on a record and what happened so far, on any module's own page (D-096). */
export function ApprovalProgress({ approval }: ApprovalProgressProps) {
  if (!approval) return null;
  return (
    <>
      <ApprovalSteps tasks={approval.tasks} />
      <ApprovalHistory actions={approval.actions} />
    </>
  );
}
