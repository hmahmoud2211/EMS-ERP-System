import type { TFunction } from 'i18next';

import { createActivitySchema } from '../schemas/activitySchema';
import { createMoveSchema } from '../schemas/moveSchema';
import { createOpportunitySchema, createStageSchema } from '../schemas/pipelineSchemas';
import { EMPTY_ACTIVITY, toActivityBody, toActivityValues } from '../utils/activityValues';
import { EMPTY_OPPORTUNITY, toOpportunityBody, toOpportunityValues } from '../utils/pipelineValues';
import { activity, opportunity } from './crmFixtures';

const t = ((key: string) => key) as unknown as TFunction;
const CAIRO = 'Africa/Cairo';

describe('an activity', () => {
  it('is planned on the clock of whoever plans it', () => {
    const values = toActivityValues(activity(), CAIRO);
    expect([values.date, values.time, values.reminder]).toEqual(['2026-12-20', '10:00', '60']);
    const { fields } = toActivityBody(values, CAIRO);
    expect(new Date(fields.scheduled_at).toISOString()).toBe('2026-12-20T08:00:00.000Z');
  });

  it('reminds of nothing that is over, and has no result before', () => {
    const planned = { ...EMPTY_ACTIVITY, date: '2026-12-20', time: '10:00', reminder: '30' };
    expect(toActivityBody(planned, CAIRO).fields).not.toHaveProperty('result');
    const over = toActivityBody({ ...planned, done: true, result: 'Agreed' }, CAIRO);
    expect(over.done).toBe(true);
    expect(over.fields).toMatchObject({ remind_minutes_before: null, result: 'Agreed' });
    expect(toActivityBody({ ...planned, kind: 'note' }, CAIRO).done).toBe(true);
  });

  it('is with somebody, on a day and at a time', () => {
    const result = createActivitySchema(t).safeParse({ ...EMPTY_ACTIVITY, subject: 'Call' });
    const paths = result.error?.issues.map(({ path }) => path.join('.'));
    expect(paths).toEqual(['customer_id', 'date', 'time']);
  });
});

describe('an opportunity', () => {
  it('reads without the zeros that only fill a scale', () => {
    const values = toOpportunityValues(opportunity());
    expect(values).toMatchObject({
      probability: '60',
      value: { amount: '1200000', currency: 'EGP' },
    });
  });

  it('leaves how likely it is to its stage, unless somebody says', () => {
    const { fields } = toOpportunityBody(EMPTY_OPPORTUNITY);
    expect(fields).not.toHaveProperty('probability');
    expect(toOpportunityBody({ ...EMPTY_OPPORTUNITY, probability: '0' }).fields.probability).toBe(
      '0',
    );
  });

  it.each(['-1', '100.5', '101', '12.345', 'often'])('is never %s percent likely', (text) => {
    const values = { ...EMPTY_OPPORTUNITY, title: 'A', customer_id: 'c', probability: text };
    const issues = createOpportunitySchema(t).safeParse(values).error?.issues ?? [];
    expect(issues.map(({ path }) => path[0])).toEqual(['probability']);
  });

  it('is lost only for a reason', () => {
    const schema = createMoveSchema(['g-lost'])(t);
    const move = (stage: string | null, reason: string | null = null) =>
      schema
        .safeParse({ stage_id: stage, lost_reason_id: reason, note: '' })
        .error?.issues.map(({ path }) => path[0]);
    expect(move(null)).toEqual(['stage_id']);
    expect(move('g-lost')).toEqual(['lost_reason_id']);
    expect(move('g-lost', 'r-price')).toBeUndefined();
    expect(move('g-won')).toBeUndefined();
  });
});

it('a stage has one name at least, and an open one says how likely it makes a sale', () => {
  const stage = { name_en: '', name_ar: '', outcome: 'open', probability: '', active: true };
  const schema = createStageSchema(t);
  expect(schema.safeParse(stage).success).toBe(false);
  expect(schema.safeParse({ ...stage, name_ar: 'معاينة' }).success).toBe(false);
  expect(schema.safeParse({ ...stage, name_ar: 'معاينة', probability: '35' }).success).toBe(true);
  expect(schema.safeParse({ ...stage, name_en: 'Won', outcome: 'won' }).success).toBe(true);
});
