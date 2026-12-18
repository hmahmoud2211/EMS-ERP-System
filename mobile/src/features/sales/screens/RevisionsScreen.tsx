import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  LifecycleBadge,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useRevisionsScreen } from '../hooks/useRevisionsScreen';

/** A quotation's revisions, the newest first: what each came to and where it ended. */
export function RevisionsScreen() {
  const { t } = useTranslation();
  const { allowed, query, rows } = useRevisionsScreen();
  const title = t('sales.revisions.title');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll={rows.length > 0} title={title}>
      {rows.length > 0 ? (
        <ListGroup>
          {rows.map(({ key, status, ...row }) => (
            <ListItem
              key={key}
              {...row}
              icon="file-document-outline"
              trailing={<LifecycleBadge status={status} />}
            />
          ))}
        </ListGroup>
      ) : (
        <QueryState query={query} />
      )}
    </ScreenContainer>
  );
}
