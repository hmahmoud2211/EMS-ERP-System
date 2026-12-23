import { apiRoutes } from '@tests/utils/appRouter';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen } from 'expo-router/testing-library';

import { CONTRACT_ROUTES, MANAGER, seller } from './contractsFixtures';

type Routes = Record<string, MockAnswer | MockHandler>;

/** The API of contracts, with `routes` over what their screens usually read. */
export function answerContracts(routes: Routes = {}, grants: Record<string, string> = MANAGER) {
  answerApi(apiRoutes({ ...CONTRACT_ROUTES, ...routes }, { '/me/bootstrap': seller(grants) }));
}

export const button = (name: string | RegExp) => screen.findByRole('button', { name });
export const press = async (name: string | RegExp) => fireEvent.press(await button(name));
export const type = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
export async function choose(field: RegExp, name: string | RegExp) {
  await press(field);
  await press(name);
}

type Method = 'post' | 'patch' | 'delete';
/** The body of the last request of its kind. */
export const sent = (method: Method, url: string) =>
  JSON.parse(String(requestsTo(method, url).at(-1)?.data)) as unknown;
/** A header of the last request of its kind. */
export const headerOf = (method: Method, url: string, name: string) =>
  requestsTo(method, url).at(-1)?.headers.get(name);
/** The filters that a list was last read with. */
export const asked = (url: string) =>
  requestsTo('get', url).at(-1)?.params as Record<string, unknown>;
/** The actions offered, of these. */
export const offered = (...names: string[]) =>
  names.filter((name) => screen.queryByRole('button', { name }));
