import * as Location from 'expo-location';

import { logger } from '@/utils/logger';

import { readPosition } from '../utils/position';

const asks = Location.requestForegroundPermissionsAsync as jest.Mock;
const reads = Location.getCurrentPositionAsync as jest.Mock;

beforeEach(() => {
  jest.useFakeTimers();
  jest.clearAllMocks();
});
afterEach(() => jest.useRealTimers());

describe('where the phone is', () => {
  it('is read once, with how sure it is', async () => {
    await expect(readPosition()).resolves.toEqual({
      latitude: 30.1,
      longitude: 31.2,
      accuracy_meters: 12,
    });
    expect(reads).toHaveBeenCalledTimes(1);
  });

  it('isn’t read without the user’s permission', async () => {
    asks.mockResolvedValueOnce({ granted: false });
    await expect(readPosition()).resolves.toBe('denied');
    expect(reads).not.toHaveBeenCalled();
  });

  it('doesn’t take an unsure phone for a sure one', async () => {
    reads.mockResolvedValueOnce({ coords: { latitude: 1, longitude: 2, accuracy: null } });
    await expect(readPosition()).resolves.toMatchObject({ accuracy_meters: 100_000 });
  });

  it('gives up after a while, and never logs where it is', async () => {
    reads.mockReturnValueOnce(new Promise(() => undefined));
    const asking = readPosition();
    await jest.advanceTimersByTimeAsync(15_000);
    await expect(asking).resolves.toBe('unavailable');

    const warn = jest.spyOn(logger, 'warn').mockImplementation(() => undefined);
    reads.mockRejectedValueOnce(new Error('30.1, 31.2'));
    await expect(readPosition()).resolves.toBe('unavailable');
    expect(warn.mock.calls).toEqual([['attendance.position_failed']]);
  });
});
