import { apiRoutes } from '@tests/utils/appRouter';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen } from 'expo-router/testing-library';

import { buyer, MANAGER, PROCUREMENT_ROUTES } from './procurementFixtures';

type Routes = Record<string, MockAnswer | MockHandler>;

/** The module's API, with `routes` over what its screens usually read. */
export function answerProcurement(routes: Routes = {}, grants: Record<string, string> = MANAGER) {
  answerApi(apiRoutes({ ...PROCUREMENT_ROUTES, ...routes }, { '/me/bootstrap': buyer(grants) }));
}

/** Presses the button of this name, or the one `at` a place among several. */
export const press = async (name: string | RegExp, at = 0) =>
  fireEvent.press((await screen.findAllByRole('button', { name }))[at]!);
export const type = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
export const mark = async (name: string | RegExp) =>
  fireEvent.press(await screen.findByRole('radio', { name }));
export const hidden = (name: string | RegExp) => screen.queryByRole('button', { name }) === null;

/** Opens a choice by its label, then takes the one named. */
export async function choose(field: RegExp, name: string | RegExp) {
  await press(field);
  await press(name);
}

type Method = 'post' | 'patch' | 'delete';
/** The body of the last request of its kind. */
export const sent = (method: Method, url: string) =>
  JSON.parse(String(requestsTo(method, url).at(-1)?.data)) as Record<string, unknown>;
/** The filters that a list was last read with. */
export const asked = (url: string) =>
  requestsTo('get', url).at(-1)?.params as Record<string, unknown>;
