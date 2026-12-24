import { useTranslation } from 'react-i18next';

import { FormRecordPicker } from '@/components';

import type { ProductListItem, ProductRead } from '../api/catalogueApi';
import { useProductScan } from '../hooks/useProductScan';
import { itemOf, useStockSources } from '../hooks/useStockSources';
import { useStockText } from '../hooks/useStockText';
import type { StockLineValues } from '../schemas/stockSchema';
import { ScanButton } from './ScanButton';
import type { StockLinesProps } from './StockLines';

export interface LineFieldsProps extends Omit<StockLinesProps, 'way'> {
  index: number;
  line: StockLineValues;
}

/** What a line brings in, and which bin it goes to: the product chosen, or scanned. */
export function LineProductFields({
  control,
  setValue,
  index,
  line,
  warehouseId,
}: LineFieldsProps) {
  const { t } = useTranslation();
  const text = useStockText();
  const sources = useStockSources();
  const at = `lines.${index}` as const;
  const choose = (product: ProductListItem | ProductRead | null) => {
    if (!product) return;
    const { id, number, kind, name_en, name_ar, unit, tracking } = product;
    const chosen = { id, number, kind, name_en, name_ar, unit, tracking };
    // What was written on another product's label isn't this one's.
    const labels = { lot_number: '', serial_numbers: '', expires_on: null };
    setValue(
      at,
      { ...line, ...labels, product_id: id, product: chosen },
      { shouldDirty: true, shouldValidate: false },
    );
  };
  const scan = useProductScan(choose);
  return (
    <>
      <FormRecordPicker
        control={control}
        name={`${at}.product_id`}
        label={t('inventory.products.one')}
        source={sources.products}
        valueLabel={line.product && text.named(line.product)}
        onChosen={(option) => choose(itemOf<ProductListItem>(option))}
        required
      />
      <ScanButton label={t('inventory.scan.title')} onScanned={scan.find} />
      <FormRecordPicker
        control={control}
        name={`${at}.location_id`}
        label={t('inventory.bins.one')}
        source={sources.bins(warehouseId)}
        valueLabel={line.location_name}
        onChosen={(bin) => setValue(`${at}.location_name`, bin?.description ?? '')}
        required
      />
    </>
  );
}
