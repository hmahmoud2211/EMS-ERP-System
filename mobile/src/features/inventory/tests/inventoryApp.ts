import { apiRoutes } from '@tests/utils/appRouter';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen } from 'expo-router/testing-library';

import { INVENTORY_ROUTES, MANAGER, reader } from './inventoryFixtures';

type Routes = Record<string, MockAnswer | MockHandler>;

/** The module's API, with `routes` over what its screens usually read. */
export function answerInventory(routes: Routes = {}, grants: Record<string, string> = MANAGER) {
  answerApi(apiRoutes({ ...INVENTORY_ROUTES, ...routes }, { '/me/bootstrap': reader(grants) }));
}

export const button = (name: string | RegExp) => screen.findByRole('button', { name });
/** Presses the button of this name, or the one `at` a place among several. */
export const press = async (name: string | RegExp, at = 0) =>
  fireEvent.press((await screen.findAllByRole('button', { name }))[at]!);
export const type = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
export const mark = async (name: string | RegExp) =>
  fireEvent.press(await screen.findByRole('radio', { name }));

/** Opens a choice by its label, then takes the one named. */
export async function choose(field: RegExp, name: string | RegExp) {
  await press(field);
  await press(name);
}

type Method = 'post' | 'patch' | 'put' | 'delete';
/** The body of the last request of its kind. */
export const sent = (method: Method, url: string) =>
  JSON.parse(String(requestsTo(method, url).at(-1)?.data)) as Record<string, unknown>;
/** The filters that a list was last read with. */
export const asked = (url: string) =>
  requestsTo('get', url).at(-1)?.params as Record<string, unknown>;
