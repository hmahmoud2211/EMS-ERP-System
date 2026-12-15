import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { recordRoute } from '@/navigation/recordRoutes';

import type { ApprovalSummary, RequestRead } from '../api/approvalsApi';
import { RequestValues } from './RequestValues';

export interface ApprovalSubjectProps {
  approval: ApprovalSummary;
  /** What was asked for, when it is a request with a form of its own. */
  request: Pick<RequestRead, 'form' | 'values' | 'names' | 'files'> | null;
}

/** What an approval is about: the request's own values, or a way to another module's record. */
export function ApprovalSubject({ approval, request }: ApprovalSubjectProps) {
  const { t } = useTranslation();
  if (request) return <RequestValues request={request} />;
  const route = recordRoute(approval.entity_type, approval.entity_id);
  if (route === null) return null;
  return (
    <ListGroup>
      <ListItem
        title={t('approvals.openRecord', { reference: approval.reference ?? '' })}
        icon="open-in-new"
        onPress={() => router.push(route)}
      />
    </ListGroup>
  );
}
