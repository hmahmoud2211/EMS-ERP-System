import { FileImportScreen } from '@/components';

import { useImportEmployeesScreen } from '../hooks/useImportEmployeesScreen';

/** Many employees at once, from a CSV file (D-112): `/employees/import`. */
export function ImportEmployeesScreen() {
  return <FileImportScreen {...useImportEmployeesScreen()} />;
}
