import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import type { z } from 'zod';

import contract from '../../../../contracts/bootstrap.schema.json';
import { bootstrapSchema, fetchBootstrap } from '../bootstrap';

jest.mock('../client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

type JsonObject = { properties: Record<string, unknown>; required?: string[] };
const defs = contract.$defs as unknown as Record<string, JsonObject>;

function keysOf(schema: z.ZodObject) {
  return Object.keys(schema.shape).sort();
}

describe('the bootstrap schema', () => {
  // The app reads what the API sends: a field added or renamed there fails here first (D-079).
  it.each([
    ['the bootstrap', contract as unknown as JsonObject, bootstrapSchema],
    ['the user', defs.MeRead!, bootstrapSchema.shape.user],
    ['an organization', defs.OrganizationSummary!, bootstrapSchema.shape.organizations.element],
    ['the branding', defs.BrandingRead!, bootstrapSchema.shape.branding],
  ])('matches the contract for %s', (_name, json, schema) => {
    expect(keysOf(schema)).toEqual(Object.keys(json.properties).sort());
  });

  it('accepts enum values added later, as text (API_CONVENTIONS §1)', () => {
    const data = syntheticBootstrap({ permissions: { 'users.view': 'a_scope_added_later' } });
    expect(bootstrapSchema.parse(data)).toEqual(data);
  });

  it('refuses an answer of the wrong shape', async () => {
    answerApi(() => ({ status: 200, data: { ...syntheticBootstrap(), user: null } }));

    await expect(fetchBootstrap()).rejects.toMatchObject({
      kind: 'unexpected',
      code: 'invalid_response',
    });
  });

  it('reads a valid answer', async () => {
    answerApi(() => ({ status: 200, data: syntheticBootstrap() }));

    await expect(fetchBootstrap()).resolves.toEqual(syntheticBootstrap());
    expect(apiRequests[0]!.url).toBe('/me/bootstrap');
  });
});
