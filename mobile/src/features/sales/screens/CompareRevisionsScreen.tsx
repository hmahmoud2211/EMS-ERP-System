import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';

import { CompareTable } from '../components/CompareTable';
import { useCompareScreen } from '../hooks/useCompareScreen';

/** Two revisions of a quotation side by side, what changed between them marked. */
export function CompareRevisionsScreen() {
  const { t } = useTranslation();
  const { allowed, query, groups, heads } = useCompareScreen();
  const title = t('sales.compare.title');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll={groups !== null} title={title}>
      {groups ? <CompareTable groups={groups} heads={heads} /> : <QueryState query={query} />}
    </ScreenContainer>
  );
}
