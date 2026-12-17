import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppCard,
  EmptyState,
  HubSections,
  LifecycleBadge,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useEmployeeServicesScreen } from '../hooks/useEmployeeServicesScreen';

/** What an employee can ask for, what is being done for them, and their own records elsewhere. */
export function EmployeeServicesScreen() {
  const { t } = useTranslation();
  const title = t('modules.employeeServices.title');
  const { allowed, query, categories, pending, sections } = useEmployeeServicesScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll title={title}>
      {pending.length > 0 && (
        <ListGroup title={t('employeeServices.pending')}>
          {pending.map(({ key, status, ...row }) => (
            <ListItem key={key} {...row} trailing={<LifecycleBadge status={status} />} />
          ))}
        </ListGroup>
      )}
      {!query.data && (
        <AppCard>
          <QueryState query={query} />
        </AppCard>
      )}
      {query.data && categories.length === 0 && (
        <EmptyState
          title={t('employeeServices.empty')}
          message={t('employeeServices.emptyMessage')}
          icon="account-heart-outline"
        />
      )}
      {categories.map((category) => (
        <ListGroup key={category.key} title={category.title}>
          {category.services.map(({ key, ...row }) => (
            <ListItem key={key} {...row} />
          ))}
        </ListGroup>
      ))}
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
