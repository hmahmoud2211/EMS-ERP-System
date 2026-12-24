import type { SyncEntry } from '@/offline';

import { linesIn, linesWith, placeOf, withKept } from '../utils/countLines';
import { CABLE_LINE, TRANSMITTER_LINE } from './stockFixtures';

const AT = '2026-12-24T09:00:00Z';
const kept = (quantity: string, at: string, state: SyncEntry['state'] = 'waiting') =>
  new Map([[placeOf(CABLE_LINE), { state, shown: { quantity, at } } as unknown as SyncEntry]]);

describe('what a count shows', () => {
  it('is what was counted here, unless somebody looked later', () => {
    const counted = { ...CABLE_LINE, counted_quantity: '90', counted_at: AT };
    const later = withKept([counted], kept('100', '2026-12-24T09:05:00Z'));
    expect(later[0]).toMatchObject({ quantity: '100', state: 'waiting' });
    const earlier = withKept([counted], kept('100', '2026-12-24T08:55:00Z'));
    expect(earlier[0]).toMatchObject({ quantity: '90', state: 'sent' });
  });

  it('is what the API has, for what it refused', () => {
    const [line] = withKept([CABLE_LINE], kept('100', AT, 'refused'));
    expect(line).toMatchObject({ quantity: null, state: 'refused' });
  });

  it('is found by what is written on it, in the view that is chosen', () => {
    const lines = withKept([CABLE_LINE, TRANSMITTER_LINE], kept('100', AT));
    expect(linesIn(lines, null, 'syn-0001')).toHaveLength(1);
    expect(linesIn(lines, 'to_count', '').map(({ line }) => line)).toEqual([TRANSMITTER_LINE]);
    expect(linesIn(lines, 'counted', '').map(({ line }) => line)).toEqual([CABLE_LINE]);
    expect(linesWith(lines, 'CABLE-1').map(({ line }) => line)).toEqual([CABLE_LINE]);
    expect(linesWith(lines, 'CABLE')).toEqual([]);
  });
});
