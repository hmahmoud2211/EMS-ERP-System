import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, NoticeCard } from '@/components';
import { joinDetails } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { ContractRead } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

export interface ContractMilestonesProps {
  contract: ContractRead;
  /** What a press opens, while the milestones may change: null keeps them as they are. */
  editing: { onMilestone: (milestoneId: string) => void; onAdd: () => void } | null;
}

/** The parts its value is billed in, in order, each on a day or on an event; and while they may
 * change, whether they come to the value yet. */
export function ContractMilestones({ contract, editing }: ContractMilestonesProps) {
  const { t } = useTranslation();
  const text = useContractText();
  const currency = contract.currency_code;
  const total = contract.milestones_total.amount;
  const balanced = plainDecimal(total) === plainDecimal(contract.value.amount);
  return (
    <>
      <ListGroup title={t('contracts.milestones.title')}>
        {contract.milestones.map((milestone) => (
          <ListItem
            key={milestone.id}
            title={milestone.title}
            subtitle={joinDetails([
              text.money(milestone.amount, currency),
              text.percent(milestone.percent),
            ])}
            meta={text.day(milestone.due_on) ?? t('contracts.milestones.onEvent')}
            icon={milestone.variation_id ? 'file-document-edit-outline' : 'flag-checkered'}
            onPress={editing ? () => editing.onMilestone(milestone.id) : undefined}
          />
        ))}
        {editing && (
          <ListItem title={t('contracts.milestones.new')} icon="plus" onPress={editing.onAdd} />
        )}
      </ListGroup>
      {editing && !balanced && (
        <NoticeCard
          tone="warning"
          title={t('contracts.milestones.unbalancedTitle')}
          message={t('contracts.milestones.unbalanced', {
            total: text.money(total, currency),
            value: text.money(contract.value.amount, currency),
          })}
        />
      )}
    </>
  );
}
