import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, EmptyState, QueryState, ScreenContainer } from '@/components';
import { usePermissions } from '@/permissions';

import { SendingBackForm } from '../components/SendingBackForm';
import { goodsReceipts, INSPECT, RECEIVE } from '../hooks/useProcurementQueries';
import { useOpenedOnce } from '../hooks/useOpenedOnce';
import type { SendingBackKind } from '../schemas/sendingBackSchema';
import { hasLeft } from '../utils/sendingBackValues';

/** Inspecting what came with a receipt, or sending it back: the route says which. */
export function SendingBackScreen({ kind }: { kind: SendingBackKind }) {
  const { t } = useTranslation();
  const { goodsReceiptId = '' } = useLocalSearchParams<{ goodsReceiptId: string }>();
  const allowed = usePermissions().can(kind === 'inspection' ? INSPECT : RECEIVE);
  const query = goodsReceipts.useOne(goodsReceiptId, allowed);
  const receipt = useOpenedOnce(query.data, (each) => hasLeft(each, kind));
  const title = t(`procurement.sendingBack.title.${kind}`);
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (receipt) return <SendingBackForm receipt={receipt} kind={kind} />;
  return (
    <ScreenContainer title={title}>
      {query.data ? (
        <EmptyState
          icon="clipboard-check-outline"
          title={t(`procurement.sendingBack.none.${kind}`)}
        />
      ) : (
        <QueryState query={query} />
      )}
    </ScreenContainer>
  );
}
