import type { components, operations, paths } from './generated/schema';

export type { components, operations, paths };

type Schemas = components['schemas'];

/** A schema of the API by name, as generated from `contracts/openapi.json`. */
export type Schema<Name extends keyof Schemas> = Schemas[Name];

export type PageInfo = Schema<'PageInfo'>;

/** A list response (API_CONVENTIONS §4): the items and the cursor page. */
export interface ListResponse<Item> {
  items: Item[];
  page: PageInfo;
}

export type TokenResponse = Schema<'TokenResponse'>;
