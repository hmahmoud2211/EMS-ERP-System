import { useQuery } from '@tanstack/react-query';

import { QueryState } from '@/components';
import { usePermissions } from '@/permissions';

import { careerQuery } from '../hooks/useProfileQueries';
import { partLinks } from '../utils/partLinks';
import { CareerSections } from './CareerSections';

/** An employee's qualifications, certificates, experience, and skills (`employees.view`), and
 * their forms for whoever may change the record (`employees.update`). */
export function CareerTab({ employeeId }: { employeeId: string }) {
  const { can } = usePermissions();
  const query = useQuery(careerQuery(employeeId));
  if (!query.data) return <QueryState query={query} />;
  const manage = can('employees.update');
  return (
    <CareerSections
      career={query.data}
      links={{
        qualifications: partLinks(employeeId, 'qualifications', manage),
        certifications: partLinks(employeeId, 'certifications', manage),
        experiences: partLinks(employeeId, 'experiences', manage),
        skills: partLinks(employeeId, 'skills', manage),
      }}
    />
  );
}
