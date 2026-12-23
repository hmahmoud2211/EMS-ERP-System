import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ChoiceSheet, QueryState, ScreenContainer } from '@/components';
import { SentRecordOutcome } from '@/features/approvals';
import { RecordDocuments } from '@/features/documents';

import { ContractCard } from '../components/ContractCard';
import { ContractGuarantees } from '../components/ContractGuarantees';
import { ContractMilestones } from '../components/ContractMilestones';
import { ContractTerms } from '../components/ContractTerms';
import { ContractVariations } from '../components/ContractVariations';
import { CONTRACT } from '../hooks/useContractQueries';
import { useContractScreen } from '../hooks/useContractScreen';

/** A contract: whom it is with and what it is worth, its terms, the milestones it is billed in,
 * its guarantees and variations, who decides on it, what may be done next, and its documents. */
export function ContractScreen() {
  const { t } = useTranslation();
  const { allowed, query, contract, milestones, guarantees, variations, outcome, types } =
    useContractScreen();
  const title = contract?.number ?? t('contracts.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!contract) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <ContractCard contract={contract} />
      <SentRecordOutcome {...outcome} />
      <ContractTerms contract={contract} />
      <ContractMilestones contract={contract} editing={milestones} />
      <ContractGuarantees guarantees={contract.guarantees} editing={guarantees} />
      <ContractVariations {...variations} />
      <RecordDocuments
        record={{ type: CONTRACT, id: contract.id, canChange: contract.can_update }}
      />
      {types && <ChoiceSheet {...types} />}
    </ScreenContainer>
  );
}
