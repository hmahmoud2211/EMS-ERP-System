import type { UseQueryResult } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { isolateLtr, joinDetails, useFormatters } from '@/localization';

import { AppButton } from './AppButton';
import { AppCard } from './AppCard';
import { AppText } from './AppText';
import { DetailRow } from './DetailRow';
import { NoticeCard } from './NoticeCard';
import { QueryState } from './states/QueryState';

export interface ImportIssueItem {
  /** The row of the sheet, where the headings are row 1; null for the whole file. */
  line: number | null;
  column: string | null;
  message: string;
}

export interface ImportCheckResult {
  issue_count: number;
  issues: readonly ImportIssueItem[];
}

export interface ImportCheckCardProps<Check extends ImportCheckResult> {
  check: UseQueryResult<Check>;
  /** What the file holds, once nothing is wrong with it, such as how many employees. */
  ready: (check: Check) => string;
  /** How to put the problems right, in the words of what the file holds. */
  advice: string;
}

/** What the check of a file to import found (D-112, D-132): nothing, so it can be imported, or
 * what to correct, where. The API's messages are in the user's language. */
export function ImportCheckCard<Check extends ImportCheckResult>({
  check,
  ready,
  advice,
}: ImportCheckCardProps<Check>) {
  const { t } = useTranslation();
  const format = useFormatters();
  if (!check.data || check.error) return <QueryState query={check} />;
  const { issue_count, issues } = check.data;
  if (issue_count === 0) {
    return <NoticeCard title={t('imports.ready')} message={ready(check.data)} />;
  }
  const count = format.number(issue_count);
  const place = ({ line, column }: ImportIssueItem) =>
    joinDetails([
      line !== null && t('imports.row', { row: format.number(line) }),
      column && isolateLtr(column),
    ]) || t('imports.wholeFile');
  return (
    <AppCard title={t('imports.problems', { count })}>
      <AppText>{advice}</AppText>
      {issues.map((issue, index) => (
        <DetailRow key={index} label={place(issue)} value={issue.message} />
      ))}
      {issues.length < issue_count && (
        <AppText tone="secondary">
          {t('imports.more', { shown: format.number(issues.length), count })}
        </AppText>
      )}
      <AppButton
        label={t('imports.checkAgain')}
        onPress={() => void check.refetch()}
        loading={check.isFetching}
        variant="secondary"
      />
    </AppCard>
  );
}
