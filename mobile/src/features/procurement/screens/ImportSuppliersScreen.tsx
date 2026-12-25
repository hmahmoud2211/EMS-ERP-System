import { FileImportScreen } from '@/components';

import { useImportSuppliersScreen } from '../hooks/useImportSuppliersScreen';

/** Many suppliers and their contacts at once, from a CSV file (Q-013):
 * `/procurement/suppliers/import`. */
export function ImportSuppliersScreen() {
  return <FileImportScreen {...useImportSuppliersScreen()} />;
}
