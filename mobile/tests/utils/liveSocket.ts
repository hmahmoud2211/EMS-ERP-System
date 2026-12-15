import { act } from 'expo-router/testing-library';

import { FakeWebSocket } from './fakeWebSocket';

/** The latest connection the app opened. */
export const liveSocket = () => FakeWebSocket.opened.at(-1);

/** Does something to the connection and lets the app react. */
export async function live(change: (socket: FakeWebSocket) => void): Promise<void> {
  const socket = liveSocket();
  if (!socket) throw new Error('The app opened no live connection.');
  await act(async () => change(socket));
}
