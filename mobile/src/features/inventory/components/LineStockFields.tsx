import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { AppButton, FormRecordPicker, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { ProductRead } from '../api/catalogueApi';
import type { StockOnHand } from '../api/stockApi';
import { useProductScan } from '../hooks/useProductScan';
import { freeOf, itemOf, useStockSources } from '../hooks/useStockSources';
import { useStockText } from '../hooks/useStockText';
import { takenFrom } from '../utils/stockValues';
import type { LineFieldsProps } from './LineProductFields';
import { ScanButton } from './ScanButton';

/** What a line takes: something that the warehouse has, in one bin, of one lot or as one item.
 * Scanning a product leaves only what there is of it to choose from. */
export function LineStockFields(props: LineFieldsProps) {
  const { control, setValue, index, line, kind, warehouseId, toWarehouseId } = props;
  const { t } = useTranslation();
  const text = useStockText();
  const sources = useStockSources();
  const [only, setOnly] = useState<ProductRead | null>(null);
  const scan = useProductScan(setOnly);
  const at = `lines.${index}` as const;
  // What a reservation keeps is issued as it is.
  if (line.reservation_id && line.product) {
    const details = [line.location_name, text.label(line.lot_number, line.serial_numbers)];
    return <ListItem title={text.named(line.product)} subtitle={joinDetails(details)} />;
  }
  const take = (held: StockOnHand | null) => {
    if (!held) return;
    const taken = takenFrom(held);
    const free = freeOf(held);
    const quantity = held.serial ? '1' : '';
    setValue(at, { ...line, ...taken, stock_id: held.id, free, quantity }, { shouldDirty: true });
  };
  return (
    <>
      <FormRecordPicker
        control={control}
        name={`${at}.stock_id`}
        label={t('inventory.lines.what')}
        helper={only ? t('inventory.lines.onlyOf', { product: text.named(only) }) : undefined}
        source={sources.onHand(warehouseId, only?.id)}
        valueLabel={line.product && text.named(line.product)}
        onChosen={(option) => take(itemOf<StockOnHand>(option))}
        required
      />
      {only ? (
        <AppButton
          label={t('inventory.lines.everything')}
          onPress={() => setOnly(null)}
          variant="tertiary"
        />
      ) : (
        <ScanButton label={t('inventory.scan.title')} onScanned={scan.find} />
      )}
      {kind === 'transfer' && (
        <FormRecordPicker
          control={control}
          name={`${at}.to_location_id`}
          label={t('inventory.lines.toBin')}
          source={sources.bins(toWarehouseId)}
          valueLabel={line.to_location_name}
          onChosen={(bin) => setValue(`${at}.to_location_name`, bin?.description ?? '')}
          required
        />
      )}
    </>
  );
}
