import type { UseQueryResult } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, AppText, DetailRow, NoticeCard, QueryState } from '@/components';
import { isolateLtr, joinDetails, useFormatters } from '@/localization';

import type { ImportCheckRead, ImportIssue } from '../api/importsApi';

/** What the check found in the file: nothing, so it can be imported, or what to correct, where. */
export function ImportCheck({ check }: { check: UseQueryResult<ImportCheckRead> }) {
  const { t } = useTranslation();
  const format = useFormatters();
  if (!check.data || check.error) return <QueryState query={check} />;
  const { employees, contracts, issue_count, issues } = check.data;
  if (issue_count === 0) {
    return (
      <NoticeCard
        title={t('employees.import.ready')}
        message={t('employees.import.counts', {
          employees: format.number(employees),
          contracts: format.number(contracts),
        })}
      />
    );
  }
  const count = format.number(issue_count);
  const place = ({ line, column }: ImportIssue) =>
    joinDetails([
      line !== null && t('employees.import.row', { row: format.number(line) }),
      column && isolateLtr(column),
    ]) || t('employees.import.wholeFile');
  return (
    <AppCard title={t('employees.import.problems', { count })}>
      <AppText>{t('employees.import.problemsMessage')}</AppText>
      {issues.map((issue, index) => (
        <DetailRow key={index} label={place(issue)} value={issue.message} />
      ))}
      {issues.length < issue_count && (
        <AppText tone="secondary">
          {t('employees.import.more', { shown: format.number(issues.length), count })}
        </AppText>
      )}
      <AppButton
        label={t('employees.import.checkAgain')}
        onPress={() => void check.refetch()}
        loading={check.isFetching}
        variant="secondary"
      />
    </AppCard>
  );
}
