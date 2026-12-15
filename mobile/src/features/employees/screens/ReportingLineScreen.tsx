import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppText,
  IdentityHeader,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useReportingLineScreen } from '../hooks/useReportingLineScreen';

/** Who the employee reports to, nearest first, and who reports to them. */
export function ReportingLineScreen() {
  const { t } = useTranslation();
  const screen = useReportingLineScreen();
  const { line } = screen;
  const title = t('employees.line.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!line) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  const row = (person: (typeof line.managers)[number]) => (
    <ListItem
      key={person.key}
      title={person.title}
      subtitle={person.subtitle}
      onPress={person.open}
    />
  );
  return (
    <ScreenContainer scroll title={title}>
      <IdentityHeader name={line.employee.title} detail={line.employee.subtitle} />
      {line.managers.length > 0 ? (
        <ListGroup title={t('employees.line.managers')}>{line.managers.map(row)}</ListGroup>
      ) : (
        <AppText tone="secondary">{t('employees.line.noManagers')}</AppText>
      )}
      {line.reports.length > 0 ? (
        <ListGroup title={t('employees.line.reports')}>{line.reports.map(row)}</ListGroup>
      ) : (
        <AppText tone="secondary">{t('employees.line.noReports')}</AppText>
      )}
    </ScreenContainer>
  );
}
