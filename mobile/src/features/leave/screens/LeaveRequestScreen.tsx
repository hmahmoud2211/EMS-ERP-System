import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  FileRow,
  ListGroup,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';
import { SentRecordOutcome } from '@/features/approvals';

import { LeaveSummaryCard } from '../components/LeaveSummaryCard';
import { useLeaveRequestScreen } from '../hooks/useLeaveRequestScreen';

/** One leave: what it is, its documents, who decides, and what may still be done with it. */
export function LeaveRequestScreen() {
  const { t } = useTranslation();
  const title = t('leave.requests.one');
  const { allowed, query, request, outcome, actions } = useLeaveRequestScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!request) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const files = request.confidential?.files ?? [];
  return (
    <ScreenContainer scroll title={request.number}>
      <LeaveSummaryCard request={request} />
      {files.length > 0 && (
        <ListGroup title={t('leave.documents.title')}>
          {files.map((file) => (
            <FileRow key={file.id} file={file} />
          ))}
        </ListGroup>
      )}
      <SentRecordOutcome {...outcome} more={actions.items} />
      <ReasonSheet {...actions.cancel} />
    </ScreenContainer>
  );
}
