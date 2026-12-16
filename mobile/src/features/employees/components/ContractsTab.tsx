import { useQuery } from '@tanstack/react-query';

import { QueryState } from '@/components';
import { usePermissions } from '@/permissions';

import { contractsQuery } from '../hooks/useProfileQueries';
import { partLinks } from '../utils/partLinks';
import { ContractsSection } from './ContractsSection';

/** An employee's contracts (`employees.contracts.view`), and their forms for whoever manages
 * them. */
export function ContractsTab({ employeeId }: { employeeId: string }) {
  const { can } = usePermissions();
  const query = useQuery(contractsQuery(employeeId));
  if (!query.data) return <QueryState query={query} />;
  const links = partLinks(employeeId, 'contracts', can('employees.contracts.manage'));
  return <ContractsSection contracts={query.data} {...links} />;
}
