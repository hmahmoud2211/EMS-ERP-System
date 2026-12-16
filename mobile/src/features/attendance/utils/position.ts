import * as Location from 'expo-location';

import type { Schema } from '@/api';
import { logger } from '@/utils/logger';
import { waitAtMost } from '@/utils/waitAtMost';

export type Position = Schema<'Position'>;
/** `denied`: the user doesn't allow it. `unavailable`: no signal, or it is switched off. */
export type PositionProblem = 'denied' | 'unavailable';

const LONGEST_WAIT_MS = 15_000;
// A phone that doesn't say how sure it is isn't taken for a sure one.
const UNSURE_METERS = 100_000;

/**
 * Where the phone is right now, asked for once as somebody checks in or out (D-104), and only if
 * their organization compares it with its places of work. Never in the background, never kept
 * beyond what is sent, and never logged.
 */
export async function readPosition(): Promise<Position | PositionProblem> {
  try {
    const { granted } = await Location.requestForegroundPermissionsAsync();
    if (!granted) return 'denied';
    const asking = Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
    if (!(await waitAtMost(asking, LONGEST_WAIT_MS))) return 'unavailable';
    const { latitude, longitude, accuracy } = (await asking).coords;
    return { latitude, longitude, accuracy_meters: accuracy ?? UNSURE_METERS };
  } catch {
    logger.warn('attendance.position_failed');
    return 'unavailable';
  }
}
