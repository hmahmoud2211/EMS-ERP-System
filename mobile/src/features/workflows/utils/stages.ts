import type { StepRead, StepWrite } from '../api/workflowsApi';

/**
 * A workflow's steps run by stage: steps that share `step_order` side by side, the stages one
 * after the other. The app numbers the stages 1, 2, 3 itself, and asks only where a step goes.
 */
export function stagesOf<Step extends { step_order: number }>(steps: readonly Step[]): Step[][] {
  const stages = new Map<number, Step[]>();
  for (const step of steps) {
    stages.set(step.step_order, [...(stages.get(step.step_order) ?? []), step]);
  }
  return [...stages.entries()].sort(([a], [b]) => a - b).map(([, stage]) => stage);
}

/** Where a step goes among the others: in a stage of its own after the nth, or with the nth. */
export type Place = `after:${number}` | `with:${number}`;

/** Where the step with this id is now; at the end for a new one. */
export function placeOf(steps: readonly StepRead[], stepId: string): Place {
  const stages = stagesOf(steps);
  const index = stages.findIndex((stage) => stage.some((step) => step.id === stepId));
  if (index < 0) return `after:${stages.length}`;
  return (stages[index]?.length ?? 0) > 1 ? `with:${index + 1}` : `after:${index}`;
}

/** A stored step as the API takes it back. */
export function toWrite({ id: _id, approver: _approver, ...step }: StepRead): StepWrite {
  return step as StepWrite;
}

const numbered = (stages: readonly StepWrite[][]): StepWrite[] =>
  stages
    .filter((stage) => stage.length > 0)
    .flatMap((stage, index) => stage.map((step) => ({ ...step, step_order: index + 1 })));

/** The steps without one of them, the stages numbered anew. */
export function withoutStep(steps: readonly StepRead[], stepId: string): StepWrite[] {
  return numbered(
    stagesOf(steps).map((stage) => stage.filter((step) => step.id !== stepId).map(toWrite)),
  );
}

/**
 * The whole list with a step put in its place, as the API takes it, and where in the list it is,
 * which the API's errors go by. Steps side by side must agree on how their stage completes, so
 * the stage takes the step's own mode.
 */
export function withStep(
  others: readonly StepWrite[],
  step: Omit<StepWrite, 'step_order'>,
  place: Place,
): { steps: StepWrite[]; index: number } {
  const stages = stagesOf(others);
  const [where, text] = place.split(':');
  const at = Number(text);
  const placed: StepWrite = { ...step, step_order: 1 };
  const beside = stages[at - 1];
  if (where === 'with' && beside) {
    const mode = step.parallel_mode;
    stages[at - 1] = [...beside.map((each) => ({ ...each, parallel_mode: mode })), placed];
  } else {
    stages.splice(at, 0, [placed]);
  }
  const index = stages.flat().indexOf(placed);
  return { steps: numbered(stages), index };
}
