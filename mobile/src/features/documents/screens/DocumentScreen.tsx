import { useTranslation } from 'react-i18next';

import { ActionList, ChoiceSheet, QueryState, ReasonSheet, ScreenContainer } from '@/components';
import { ApprovalProgress } from '@/features/approvals';

import { DocumentSummaryCard } from '../components/DocumentSummaryCard';
import { DocumentVersions } from '../components/DocumentVersions';
import { useDocumentScreen } from '../hooks/useDocumentScreen';

/** A document: what it is, its files, its approval, and what may be done with it. */
export function DocumentScreen() {
  const { t } = useTranslation();
  const { query, document, versions, approval, actions } = useDocumentScreen();
  if (!document) {
    return (
      <ScreenContainer title={t('documents.document')}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={document.title}>
      <DocumentVersions document={document} versions={versions} />
      <DocumentSummaryCard document={document} />
      <ApprovalProgress approval={approval} />
      <ActionList title={t('actions.title')} items={actions.items} />
      <ChoiceSheet
        {...actions.submit}
        title={t('documents.submit.title')}
        message={t('documents.submit.message')}
      />
      <ReasonSheet
        {...actions.withdraw}
        title={t('documents.withdraw.title')}
        message={t('documents.withdraw.message')}
        label={t('approvals.fields.comment')}
        confirmLabel={t('documents.actions.withdraw')}
        destructive
      />
    </ScreenContainer>
  );
}
