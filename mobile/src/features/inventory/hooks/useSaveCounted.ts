import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { joinDetails } from '@/localization';
import { sendOrKeep } from '@/offline';
import { withRenamedFields } from '@/validation/renameApiFields';

import { type CountLine, countLinesPath } from '../api/stockControlApi';
import { type CountedHere, placeOf, toCounted } from '../utils/countLines';
import { COUNT_LANE, countLinesKey } from './useCountQueries';
import { counts } from './useStockQueries';
import { useStockText } from './useStockText';

/**
 * Saves what was counted in one place: at once, or on this device until the API can be reached. It
 * says when it was seen, as the ledger may have moved on by the time it arrives (D-165).
 */
export function useSaveCounted(countId: string) {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useStockText();
  return async (line: CountLine, quantity: string): Promise<void> => {
    const counted: CountedHere = { quantity, at: new Date().toISOString() };
    const sending = sendOrKeep({
      title: 'inventory.counts.change',
      named: joinDetails([
        text.named(line.product),
        line.location.code,
        text.label(line.lot_number, line.serial_number),
      ]),
      lane: COUNT_LANE,
      method: 'PUT',
      path: countLinesPath(countId),
      part: placeOf(line),
      body: { lines: [toCounted(line, counted)] },
      refreshes: [[...counts.keys.detail(countId)]],
      merges: [
        {
          queryKey: countLinesKey(countId),
          id: line.id,
          values: { counted_quantity: quantity, counted_at: counted.at },
        },
      ],
      shown: counted,
    });
    const result = await withRenamedFields(
      sending,
      (field) => field.replace(/^lines\.0\.counted_quantity$/, 'quantity'),
      ({ field, message }) =>
        field === 'lines.0.counted_at' ? t('inventory.counts.clockProblem') : message,
    );
    toast(t(`inventory.counts.${result}`));
  };
}
