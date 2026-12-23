import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { AmendmentRead, VariationRead } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

export interface ContractVariationsProps {
  variations: VariationRead[];
  amendments: AmendmentRead[];
  currency: string;
  onVariation: (variationId: string) => void;
  /** Raises one, while the contract is active, for whoever may. */
  onAdd: (() => void) | null;
}

/** The variation orders raised on it, and the amendments the accepted ones made. */
export function ContractVariations(props: ContractVariationsProps) {
  const { variations, amendments, currency, onVariation, onAdd } = props;
  const { t } = useTranslation();
  const text = useContractText();
  if (variations.length === 0 && !onAdd) return null;
  return (
    <>
      <ListGroup title={t('contracts.variations.title')}>
        {variations.map((variation) => (
          <ListItem
            key={variation.id}
            title={variation.title}
            subtitle={joinDetails([
              variation.number,
              text.amount(variation.amount, currency, true),
              variation.extension_days > 0 &&
                t('contracts.variations.extends', { days: text.days(variation.extension_days) }),
            ])}
            icon="file-document-edit-outline"
            trailing={<LifecycleBadge status={variation.status} />}
            onPress={() => onVariation(variation.id)}
          />
        ))}
        {onAdd && <ListItem title={t('contracts.variations.new')} icon="plus" onPress={onAdd} />}
      </ListGroup>
      {amendments.length > 0 && (
        <ListGroup title={t('contracts.amendments.title')}>
          {amendments.map((amendment) => (
            <ListItem
              key={amendment.id}
              title={t('contracts.amendments.number', { no: text.count(amendment.amendment_no) })}
              subtitle={t('contracts.amendments.value', {
                before: text.money(amendment.value_before, currency),
                after: text.money(amendment.value_after, currency),
              })}
              meta={joinDetails([
                text.day(amendment.made_on),
                amendment.ends_on_after !== amendment.ends_on_before &&
                  t('contracts.amendments.ends', { day: text.day(amendment.ends_on_after) }),
              ])}
              icon="history"
            />
          ))}
        </ListGroup>
      )}
    </>
  );
}
