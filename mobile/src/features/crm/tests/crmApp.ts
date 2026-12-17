import { apiRoutes } from '@tests/utils/appRouter';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen } from 'expo-router/testing-library';

import { CRM_ROUTES, MANAGER, seller } from './crmFixtures';

type Routes = Record<string, MockAnswer | MockHandler>;

/** The CRM's API, with `routes` over what its screens usually read. */
export function answerCrm(routes: Routes = {}, grants: Record<string, string> = MANAGER) {
  answerApi(apiRoutes({ ...CRM_ROUTES, ...routes }, { '/me/bootstrap': seller(grants) }));
}

export const button = (name: string | RegExp) => screen.findByRole('button', { name });
export const press = async (name: string | RegExp) => fireEvent.press(await button(name));
export const type = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);

/** Opens a choice by its label, then takes the one named. */
export async function choose(field: RegExp, name: string | RegExp) {
  await press(field);
  await press(name);
}

type Method = 'post' | 'patch' | 'delete';
/** The body of the last request of its kind. */
export const sent = (method: Method, url: string) =>
  JSON.parse(String(requestsTo(method, url).at(-1)?.data)) as unknown;
/** The filters that a list was last read with. */
export const asked = (url: string) =>
  requestsTo('get', url).at(-1)?.params as Record<string, unknown>;
/** The actions offered, of these. */
export const offered = (...names: string[]) =>
  names.filter((name) => screen.queryByRole('button', { name }));
