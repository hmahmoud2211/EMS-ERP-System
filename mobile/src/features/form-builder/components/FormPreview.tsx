import { useForm } from 'react-hook-form';

import {
  DynamicForm,
  type DynamicFormDefinition,
  type DynamicFormValues,
  initialValues,
} from '@/components';
import { useEmployeeSource } from '@/features/employees';
import { useDepartmentSource } from '@/features/organizations';

/** The form as a requester fills it in. Nothing is sent, so files can't be added. */
export function FormPreview({ definition }: { definition: DynamicFormDefinition }) {
  const { control } = useForm<DynamicFormValues>({
    defaultValues: { values: initialValues(definition) },
  });
  const employee = useEmployeeSource();
  const department = useDepartmentSource();
  return (
    <DynamicForm
      definition={definition}
      control={control}
      sources={{ employee, department, filePurpose: null }}
    />
  );
}
