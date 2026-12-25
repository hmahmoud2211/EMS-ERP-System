import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { ReturnCard } from '../components/ReturnCard';
import { purchaseReturns, VIEW } from '../hooks/useProcurementQueries';
import { useReceiptLineText } from '../hooks/useReceiptLineText';

/** What went back to a supplier with one return. */
export function PurchaseReturnScreen() {
  const { t } = useTranslation();
  const { purchaseReturnId = '' } = useLocalSearchParams<{ purchaseReturnId: string }>();
  const allowed = usePermissions().can(VIEW);
  const query = purchaseReturns.useOne(purchaseReturnId, allowed);
  const { row } = useReceiptLineText();
  const back = query.data;
  const title = back?.number ?? t('procurement.returns.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!back) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const goodsReceiptId = back.goods_receipt.id;
  return (
    <ScreenContainer scroll title={title} named>
      <ReturnCard back={back} />
      <ListGroup title={t('procurement.returns.lines')}>
        {back.lines.map((line) => (
          <ListItem key={line.id} {...row(line)} />
        ))}
      </ListGroup>
      <ActionList
        title={t('actions.title')}
        items={[
          {
            key: 'receipt',
            label: t('procurement.returns.openReceipt'),
            icon: 'package-variant-closed',
            onPress: () =>
              router.push({ pathname: ROUTES.goodsReceipt, params: { goodsReceiptId } }),
          },
        ]}
      />
    </ScreenContainer>
  );
}
