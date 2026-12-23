import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { GuaranteeRead } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

export interface ContractGuaranteesProps {
  guarantees: GuaranteeRead[];
  /** What a press opens: a guarantee, and a new one while they may be added. */
  editing: { onGuarantee: (guaranteeId: string) => void; onAdd: (() => void) | null } | null;
}

/** The bank guarantees given for it, each until it expires or is given back. */
export function ContractGuarantees({ guarantees, editing }: ContractGuaranteesProps) {
  const { t } = useTranslation();
  const text = useContractText();
  if (guarantees.length === 0 && !editing?.onAdd) return null;
  return (
    <ListGroup title={t('contracts.guarantees.title')}>
      {guarantees.map((guarantee) => {
        const expires = text.day(guarantee.expires_on);
        return (
          <ListItem
            key={guarantee.id}
            title={text.kind(guarantee.kind)}
            subtitle={joinDetails([
              guarantee.issuer,
              text.money(guarantee.amount.amount, guarantee.amount.currency),
            ])}
            meta={expires ? t('contracts.guarantees.expires', { day: expires }) : undefined}
            icon="shield-check-outline"
            trailing={<LifecycleBadge status={guarantee.expired ? 'expired' : guarantee.status} />}
            onPress={editing ? () => editing.onGuarantee(guarantee.id) : undefined}
          />
        );
      })}
      {editing?.onAdd && (
        <ListItem title={t('contracts.guarantees.new')} icon="plus" onPress={editing.onAdd} />
      )}
    </ListGroup>
  );
}
