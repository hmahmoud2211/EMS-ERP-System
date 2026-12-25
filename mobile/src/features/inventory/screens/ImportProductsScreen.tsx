import { FileImportScreen } from '@/components';

import { useImportProductsScreen } from '../hooks/useImportProductsScreen';

/** Many products at once, from a CSV file (Q-013): `/inventory/products/import`. */
export function ImportProductsScreen() {
  return <FileImportScreen {...useImportProductsScreen()} />;
}
