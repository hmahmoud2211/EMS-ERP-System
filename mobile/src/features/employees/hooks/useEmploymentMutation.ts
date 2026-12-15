import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { employeesApi } from '../api/employeesApi';
import { directory, employees } from './useEmployeeQueries';

export type EmploymentChange =
  | { name: 'suspend' | 'reinstate'; version: number }
  | { name: 'end'; version: number; leftOn: string }
  | { name: 'delete' };

/** Suspend, reinstate, end, or delete one employee; the lists and the record refresh after. */
export function useEmploymentMutation(id: string) {
  return useStepUpMutation(
    async (change: EmploymentChange): Promise<void> => {
      if (change.name === 'delete') await employeesApi.remove(id);
      else if (change.name === 'end') {
        await employeesApi.endEmployment(id, { version: change.version, left_on: change.leftOn });
      } else await employeesApi.act(id, change.name, { version: change.version });
    },
    [employees.keys.all, directory.keys.all],
  );
}
