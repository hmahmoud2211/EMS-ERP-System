import { type UploadItem, uploadedIds } from '@/utils/uploads';
import { orNull } from '@/validation/fields';

import type { EmployeeCreate, EmployeeRead } from '../api/employeesApi';
import type { EmployeeValues } from '../schemas/employeeFormSchema';

// The form's values and the API's body (`EmployeeCreate`, `EmployeeUpdate`).
export const EMPTY_EMPLOYEE: EmployeeValues = {
  employee_code: '',
  full_name_en: '',
  full_name_ar: '',
  work_email: '',
  work_phone: '',
  branch_id: null,
  department_id: null,
  team_id: null,
  job_position_id: null,
  manager_employee_id: null,
  user_id: null,
  is_department_head: false,
  is_team_lead: false,
  joined_on: null,
  photo_file_id: [],
};

/** The fields the API may find fault with, by the names it has for them. */
export const EMPLOYEE_FIELDS = Object.keys(EMPTY_EMPLOYEE) as (keyof EmployeeValues)[];

/** The photo a record has: the API gives only its id, so the form calls it `name`. */
function storedPhoto(id: string | null, name: string): UploadItem[] {
  return id === null ? [] : [{ key: id, fileId: id, name, size: null, state: 'done' }];
}

export function toEmployeeValues(employee: EmployeeRead, photoName: string): EmployeeValues {
  return {
    employee_code: employee.employee_code,
    full_name_en: employee.full_name_en ?? '',
    full_name_ar: employee.full_name_ar ?? '',
    work_email: employee.work_email ?? '',
    work_phone: employee.work_phone ?? '',
    branch_id: employee.branch.id,
    department_id: employee.department.id,
    team_id: employee.team?.id ?? null,
    job_position_id: employee.job_position?.id ?? null,
    manager_employee_id: employee.manager?.id ?? null,
    user_id: employee.user_id,
    is_department_head: employee.is_department_head,
    is_team_lead: employee.is_team_lead,
    joined_on: employee.joined_on,
    photo_file_id: storedPhoto(employee.photo_file_id, photoName),
  };
}

/** Every field, the placement's too: changing the department moves nothing else (D-036). A photo
 * that stays isn't sent again, as one the virus check refused since would stop the rest. */
export function toEmployeeBody(
  { photo_file_id: photo, ...values }: EmployeeValues,
  employee?: EmployeeRead,
): EmployeeCreate {
  const photoId = uploadedIds(photo)[0] ?? null;
  return {
    ...values,
    ...(photoId === (employee?.photo_file_id ?? null) ? {} : { photo_file_id: photoId }),
    full_name_en: orNull(values.full_name_en),
    full_name_ar: orNull(values.full_name_ar),
    work_email: orNull(values.work_email),
    work_phone: orNull(values.work_phone),
    // The schema has checked these three.
    branch_id: values.branch_id ?? '',
    department_id: values.department_id ?? '',
    joined_on: values.joined_on ?? '',
  };
}
