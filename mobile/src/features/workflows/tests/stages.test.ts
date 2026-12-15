import type { StepRead, StepWrite } from '../api/workflowsApi';
import { placeOf, stagesOf, toWrite, withoutStep, withStep } from '../utils/stages';
import { syntheticStep } from './workflowFixtures';

const MANAGER = syntheticStep('manager', { step_order: 2 });
const FINANCE = syntheticStep('finance', { step_order: 5, parallel_mode: 'any' });
const LEGAL = syntheticStep('legal', { step_order: 5, parallel_mode: 'any' });
const STEPS = [FINANCE, MANAGER, LEGAL];
const order = (steps: readonly StepWrite[]) =>
  steps.map((step) => `${step.step_order} ${step.name_en} ${step.parallel_mode}`);
const others = (...steps: StepRead[]) => steps.map(toWrite);
const { step_order: _order, ...ADDED } = toWrite(syntheticStep('added'));

describe('workflow stages', () => {
  it('group the steps by their order, whatever gaps it has', () => {
    expect(stagesOf(STEPS).map((stage) => stage.map((step) => step.id))).toEqual([
      ['manager'],
      ['finance', 'legal'],
    ]);
  });

  it('say where a step is, and that a new one goes last', () => {
    expect(placeOf(STEPS, 'manager')).toBe('after:0');
    expect(placeOf(STEPS, 'legal')).toBe('with:2');
    expect(placeOf(STEPS, '')).toBe('after:2');
  });

  it('send a step back without what only reading gives', () => {
    expect(toWrite(MANAGER)).not.toHaveProperty('id');
    expect(toWrite(MANAGER)).not.toHaveProperty('approver');
  });

  it('put a step in a stage of its own, and number the stages anew', () => {
    const { steps, index } = withStep(others(...STEPS), ADDED, 'after:1');
    expect(order(steps)).toEqual(['1 manager all', '2 added all', '3 finance any', '3 legal any']);
    expect(index).toBe(1);
  });

  it('put a step beside others, which then complete as it does', () => {
    const { steps, index } = withStep(others(...STEPS), ADDED, 'with:2');
    expect(order(steps)).toEqual(['1 manager all', '2 finance all', '2 legal all', '2 added all']);
    expect(index).toBe(3);
  });

  it('start a workflow with its first step', () => {
    expect(withStep([], ADDED, 'after:0')).toEqual({
      steps: [{ ...ADDED, step_order: 1 }],
      index: 0,
    });
  });

  it('take a step out, and its stage when it was alone', () => {
    expect(order(withoutStep(STEPS, 'manager'))).toEqual(['1 finance any', '1 legal any']);
    expect(order(withoutStep(STEPS, 'finance'))).toEqual(['1 manager all', '2 legal any']);
  });
});
