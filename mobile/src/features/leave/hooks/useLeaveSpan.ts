import type { LeaveType } from '../api/setUpApi';
import type { SpanValues } from '../schemas/leaveSchemas';
import { useLeaveText } from './useLeaveText';

export interface LeaveSpanOptions {
  values: SpanValues;
  /** The types that may be chosen. */
  types: readonly LeaveType[];
  /** The first day that may be chosen, if the type has one. */
  earliest?: string;
  setEnd: (date: string) => void;
}

/** What `SpanFields` offers, by what is chosen so far. */
export function useLeaveSpan({ values, types, earliest, setEnd }: LeaveSpanOptions) {
  const text = useLeaveText();
  const { leave_type_id: chosen, starts_on: start, ends_on: end } = values;
  const halfDays = types.find(({ id }) => id === chosen)?.allows_half_days ?? false;
  return {
    halfDays,
    types: types.map((type) => ({ value: type.id, label: text.type(type) })),
    halves:
      !halfDays || !start || !end ? null : start === end ? ('day' as const) : ('ends' as const),
    earliest,
    /** Most leave is asked for day by day: the last day starts as the first. */
    onStartChosen: (date: string) => {
      if (!end || end < date) setEnd(date);
    },
  };
}
