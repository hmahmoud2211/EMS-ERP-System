import { FileImportScreen } from '@/components';

import { useImportCustomersScreen } from '../hooks/useImportCustomersScreen';

/** Many customers and their contacts at once, from a CSV file (Q-013): `/crm/customers/import`. */
export function ImportCustomersScreen() {
  return <FileImportScreen {...useImportCustomersScreen()} />;
}
