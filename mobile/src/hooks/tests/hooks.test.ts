import { onlineManager } from '@tanstack/react-query';
import { act, renderHook } from '@testing-library/react-native';
import { addNetworkStateListener, getNetworkStateAsync, type NetworkState } from 'expo-network';

import { useNetworkStatus } from '@/api';
import { SEARCH_DEBOUNCE_MS, useDebouncedValue } from '@/hooks/useDebouncedValue';

describe('useDebouncedValue', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it('settles once the value stops changing', async () => {
    const { result, rerender } = await renderHook(
      ({ value }: { value: string }) => useDebouncedValue(value),
      {
        initialProps: { value: 'a' },
      },
    );
    expect(result.current).toBe('a');

    await rerender({ value: 'ab' });
    await act(async () => jest.advanceTimersByTime(SEARCH_DEBOUNCE_MS - 100));
    await rerender({ value: 'abc' });
    await act(async () => jest.advanceTimersByTime(SEARCH_DEBOUNCE_MS - 1));
    // Each keystroke restarts the wait: "ab" is never searched for.
    expect(result.current).toBe('a');

    await act(async () => jest.advanceTimersByTime(1));
    expect(result.current).toBe('abc');
  });
});

describe('useNetworkStatus', () => {
  const listener = () =>
    jest.mocked(addNetworkStateListener).mock.calls.at(-1)![0] as (state: NetworkState) => void;

  afterEach(() => {
    onlineManager.setEventListener(() => undefined);
    onlineManager.setOnline(true);
  });

  it('starts from the device’s state', async () => {
    jest
      .mocked(getNetworkStateAsync)
      .mockResolvedValueOnce({ isConnected: false, isInternetReachable: false });
    await renderHook(() => useNetworkStatus());
    await act(async () => {});

    expect(onlineManager.isOnline()).toBe(false);
  });

  it('follows the device going offline and back', async () => {
    await renderHook(() => useNetworkStatus());
    await act(async () => {});
    expect(onlineManager.isOnline()).toBe(true);

    await act(async () => listener()({ isConnected: true, isInternetReachable: false }));
    expect(onlineManager.isOnline()).toBe(false);
    await act(async () => listener()({ isConnected: false }));
    expect(onlineManager.isOnline()).toBe(false);
    await act(async () => listener()({ isConnected: true, isInternetReachable: true }));
    expect(onlineManager.isOnline()).toBe(true);
  });

  it('counts an unknown reachability as online: only a known loss is offline', async () => {
    await renderHook(() => useNetworkStatus());
    await act(async () => {});
    await act(async () => listener()({ isConnected: false }));
    expect(onlineManager.isOnline()).toBe(false);

    // Connected, with reachability not known yet.
    await act(async () => listener()({ isConnected: true }));
    expect(onlineManager.isOnline()).toBe(true);
  });
});
