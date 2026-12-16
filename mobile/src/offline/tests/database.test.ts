import { offlineFileExists, resetOfflineFiles, sqlite } from '@tests/utils/fakeSqlite';
import * as SecureStore from 'expo-secure-store';

import { allowOfflineStore, offlineStore, wipeOfflineStore } from '../database';

type Store = typeof import('../database');

const savedKey = () => SecureStore.getItemAsync('ems.offline-key');

/** The module as it is after the app was closed and opened again, on the same device. */
function afterRestart(): Store {
  const device = jest.requireMock<object>('expo-sqlite');
  const keychain = jest.requireMock<object>('expo-secure-store');
  let store: Store | undefined;
  jest.isolateModules(() => {
    jest.doMock('expo-sqlite', () => device);
    jest.doMock('expo-secure-store', () => keychain);
    store = jest.requireActual<Store>('../database');
  });
  store!.allowOfflineStore();
  return store!;
}

async function write(store: Store['offlineStore'], id: string): Promise<void> {
  const db = await store();
  await db!.runAsync('INSERT INTO sync_entries (id, entry) VALUES (?, ?)', id, '{}');
}

async function ids(store: Store['offlineStore']): Promise<string[]> {
  const rows = await (await store())!.getAllAsync<{ id: string }>('SELECT id FROM sync_entries');
  return rows.map((row) => row.id);
}

beforeEach(async () => {
  jest.spyOn(console, 'warn').mockImplementation(() => undefined);
  await wipeOfflineStore();
  (SecureStore as unknown as { __reset: () => void }).__reset();
  resetOfflineFiles();
  jest.mocked(SecureStore.setItemAsync).mockClear();
});

afterEach(() => jest.restoreAllMocks());

describe('the offline store', () => {
  it('stays closed without a session', async () => {
    await expect(offlineStore()).resolves.toBeNull();
    expect(offlineFileExists()).toBe(false);
    await expect(savedKey()).resolves.toBeNull();
  });

  it('is opened with a random key that never leaves the device', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');

    await expect(savedKey()).resolves.toMatch(/^[0-9a-f]{64}$/);
    expect(SecureStore.setItemAsync).toHaveBeenCalledTimes(1);
    expect(jest.mocked(SecureStore.setItemAsync).mock.calls[0]![2]).toEqual({
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });
  });

  it('is opened once, however many ask at the same time', async () => {
    allowOfflineStore();
    const opened = await Promise.all([offlineStore(), offlineStore(), offlineStore()]);
    expect(new Set(opened).size).toBe(1);
    expect(SecureStore.setItemAsync).toHaveBeenCalledTimes(1);
  });

  it('has what was stored after the app was closed', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    await expect(ids(afterRestart().offlineStore)).resolves.toEqual(['a']);
  });

  it('stores nothing with a SQLite that cannot encrypt', async () => {
    sqlite.cipher = false;
    allowOfflineStore();
    await expect(offlineStore()).resolves.toBeNull();
    expect(console.warn).toHaveBeenCalledWith('offline.store_unavailable', {
      reason: 'not_encrypted',
    });
  });

  it('starts again, empty, when its key is lost', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    await SecureStore.deleteItemAsync('ems.offline-key');

    const { offlineStore: reopened } = afterRestart();
    await expect(ids(reopened)).resolves.toEqual([]);
    expect(console.warn).toHaveBeenCalledWith('offline.store_replaced', {});
  });

  it('keeps everything when it cannot be opened for another reason, and tries again', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    const { offlineStore: reopened } = afterRestart();
    sqlite.openFails = true;
    await expect(reopened()).resolves.toBeNull();
    sqlite.openFails = false;
    await expect(ids(reopened)).resolves.toEqual(['a']);
  });
});

describe('wiping the offline store', () => {
  it('deletes the file and its key, and closes the store', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    await wipeOfflineStore();

    expect(offlineFileExists()).toBe(false);
    await expect(savedKey()).resolves.toBeNull();
    await expect(offlineStore()).resolves.toBeNull();
    expect(offlineFileExists()).toBe(false);
  });

  it('deletes what an earlier run left, without opening it', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    await afterRestart().wipeOfflineStore();
    expect(offlineFileExists()).toBe(false);
  });

  it('wins over an opening that is still under way', async () => {
    allowOfflineStore();
    const opening = offlineStore();
    const wiped = wipeOfflineStore();
    await expect(opening).resolves.toBeNull();
    await wiped;
    expect(offlineFileExists()).toBe(false);
  });

  it('deletes the file even when the keychain fails', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    jest.mocked(SecureStore.deleteItemAsync).mockRejectedValueOnce(new Error('keychain'));
    await expect(wipeOfflineStore()).rejects.toThrow('keychain');
    expect(offlineFileExists()).toBe(false);
  });

  it('is over before a new session opens the store', async () => {
    allowOfflineStore();
    await write(offlineStore, 'a');
    const wiped = wipeOfflineStore();
    allowOfflineStore();
    const next = offlineStore();
    await wiped;
    expect(await next).not.toBeNull();
    await expect(ids(offlineStore)).resolves.toEqual([]);
  });
});
