import type { Control, FieldValues, Path } from 'react-hook-form';

import { FormRecordPicker } from '@/components';

import type { OwnerChoice } from '../hooks/useOwnerChoice';

export interface OwnerFieldProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding an account's id, or null for whoever saves it. */
  name: Path<Values>;
  /** Translated: "Account manager". */
  label: string;
  /** Translated: what happens without a choice. */
  helper?: string;
  choice: OwnerChoice;
}

/** Who is in charge of a record, for whoever may put somebody else in charge. */
export function OwnerField<Values extends FieldValues>({
  choice: { people, ownerLabel, choosesOwner },
  ...field
}: OwnerFieldProps<Values>) {
  if (!choosesOwner) return null;
  return <FormRecordPicker {...field} source={people} valueLabel={ownerLabel} />;
}
