import { createContext, useContext } from 'react';

import { isApiError } from '@/api';

/** Rejects `run` when the user closes the step-up sheet instead of confirming. */
export class StepUpCancelledError extends Error {
  override readonly name = 'StepUpCancelledError';
}

export function isStepUpCancelled(error: unknown): error is StepUpCancelledError {
  return error instanceof StepUpCancelledError;
}

export function needsStepUp(error: unknown): boolean {
  return isApiError(error) && error.code === 'reauthentication_required';
}

export interface StepUp {
  /**
   * Runs an action the API protects with a recent sign-in (`403 reauthentication_required`).
   * When the API asks, the user confirms their identity and the action runs once more.
   */
  run: <Result>(action: () => Promise<Result>) => Promise<Result>;
}

export const StepUpContext = createContext<StepUp | null>(null);

export function useStepUp(): StepUp {
  const stepUp = useContext(StepUpContext);
  if (!stepUp) throw new Error('useStepUp needs a StepUpProvider.');
  return stepUp;
}
