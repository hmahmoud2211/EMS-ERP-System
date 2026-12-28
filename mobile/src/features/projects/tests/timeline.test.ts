import { possibleParents, toPartBody } from '../utils/planValues';
import { placeIn, spanOf, taskSpan, timelineRows } from '../utils/timeline';
import { DRAWINGS, listedTask, milestone, part, SITE } from './planFixtures';

const PARTS = [part(), DRAWINGS, SITE];
const inDrawings = listedTask({ id: 'a', element_id: 'w-2' });
const inDesign = listedTask({
  id: 'b',
  element_id: 'w-1',
  starts_on: '2027-01-02',
  due_on: '2027-01-05',
});
const inNone = listedTask({ id: 'c', starts_on: null, due_on: null });

describe('the timeline', () => {
  it('places a task on its days, on its one day, or nowhere', () => {
    expect(taskSpan(inDrawings)).toEqual({ from: '2026-12-20', to: '2026-12-31' });
    expect(taskSpan({ starts_on: null, due_on: '2026-12-31' })).toEqual({
      from: '2026-12-31',
      to: '2026-12-31',
    });
    expect(taskSpan(inNone)).toBeNull();
    expect(spanOf([null])).toBeNull();
  });

  it('shows one level: a part spans everything in it, and milestones stand at the top', () => {
    const all = [inDrawings, inDesign, inNone];
    const top = timelineRows(PARTS, all, [milestone({ reached_on: '2027-01-08' })], null);
    expect(top.map(({ id, span }) => [id, span?.from, span?.to])).toEqual([
      ['w-1', '2026-12-20', '2027-01-05'],
      ['w-3', undefined, undefined],
      ['c', undefined, undefined],
      ['ms-1', '2027-01-08', '2027-01-08'],
    ]);
    const within = timelineRows(PARTS, all, [milestone()], 'w-1');
    expect(within.map(({ id }) => id)).toEqual(['w-2', 'b']);
  });

  it('keeps a task whose part is not known yet, at the top', () => {
    const rows = timelineRows([], [inDrawings], [], null);
    expect(rows.map(({ id }) => id)).toEqual(['a']);
  });

  it('counts both ends, over a change of the clocks too', () => {
    const whole = { from: '2026-10-25', to: '2026-11-03' };
    expect(placeIn({ from: '2026-10-30', to: '2026-11-03' }, whole)).toEqual({
      start: 0.5,
      length: 0.5,
    });
    expect(placeIn({ from: '2026-10-25', to: '2026-10-25' }, whole)).toEqual({
      start: 0,
      length: 0.1,
    });
  });
});

describe('a part', () => {
  it('stands neither under itself nor under what is in it', () => {
    expect(possibleParents(PARTS, 'w-1').map(({ id }) => id)).toEqual(['w-3']);
    expect(possibleParents(PARTS)).toHaveLength(3);
  });

  it('sends its place only when it was changed', () => {
    const values = { name: ' Site ', parent_id: '', position: '2' };
    expect(toPartBody(values, SITE)).toEqual({ name: 'Site', parent_id: null });
    expect(toPartBody({ ...values, position: '1' }, SITE)).toHaveProperty('position', 1);
    expect(toPartBody({ ...values, position: '' })).not.toHaveProperty('position');
  });
});
