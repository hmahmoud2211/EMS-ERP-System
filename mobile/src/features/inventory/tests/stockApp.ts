import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';

import { answerInventory } from './inventoryApp';
import { STOCK_MANAGER, STOCK_ROUTES } from './stockFixtures';

/** The module's API with its stock, for somebody with `grants`. */
export function answerStock(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = STOCK_MANAGER,
) {
  answerInventory({ ...STOCK_ROUTES, ...routes }, grants);
}
