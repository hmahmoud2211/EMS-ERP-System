import { useTranslation } from 'react-i18next';

import { AppButton, QueryState, type QueryStateProps, StateMessage } from '@/components';
import { isolateLtr } from '@/localization';

export interface ScanResultProps {
  query: QueryStateProps['query'];
  /** The barcode that no product has. */
  missing: string | null;
  /** Adds a product with it, for whoever may. */
  add?: { label: string; onPress: () => void };
  onAgain: () => void;
}

/** What came of a scan while no product has opened: the search itself, its error, or nothing
 * found. */
export function ScanResult({ query, missing, add, onAgain }: ScanResultProps) {
  const { t } = useTranslation();
  return (
    <>
      {missing === null ? (
        <QueryState query={query} />
      ) : (
        <StateMessage
          icon="barcode-scan"
          title={t('inventory.scan.missingTitle')}
          message={t('inventory.scan.missingMessage', { code: isolateLtr(missing) })}
          action={add}
        />
      )}
      <AppButton label={t('inventory.scan.again')} onPress={onAgain} variant="tertiary" />
    </>
  );
}
