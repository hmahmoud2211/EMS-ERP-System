import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import type { RfqLineRead } from '../api/purchasingApi';
import { useAskedSuppliers } from './useAskedSuppliers';
import { rfqs, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useRfqActions } from './useRfqActions';

/** One request for quotation: what for, who is asked, and what each answered. */
export function useRfqScreen() {
  const text = useProcurementText();
  const { rfqId = '' } = useLocalSearchParams<{ rfqId: string }>();
  const allowed = usePermissions().can(VIEW);
  const query = rfqs.useOne(rfqId, allowed);
  const rfq = query.data;
  return {
    allowed,
    query,
    rfq,
    line: (line: RfqLineRead) => ({
      title: text.what(line),
      subtitle: line.note ?? undefined,
      value: text.quantity(line.quantity, line.unit),
    }),
    suppliers: useAskedSuppliers(rfq),
    actions: useRfqActions(rfq),
  };
}
