import { isZeroDecimal, subtractDecimals } from '@/utils/decimals';

import type { OperationMove } from '../api/stockApi';

export interface Outstanding {
  move: OperationMove;
  /** How much of it hasn't come back. */
  outstanding: string;
}

/** What of an issue is still out. */
export function outstandingOf(moves: readonly OperationMove[]): Outstanding[] {
  return moves
    .map((move) => ({
      move,
      outstanding: subtractDecimals(move.quantity, move.returned_quantity) ?? move.quantity,
    }))
    .filter(({ outstanding }) => !isZeroDecimal(outstanding));
}
