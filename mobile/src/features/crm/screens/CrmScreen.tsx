import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, HubSections, ScreenContainer } from '@/components';
import { useHubSections } from '@/hooks/useHubSections';
import { usePermissions } from '@/permissions';

import { PipelineSummaryCard } from '../components/PipelineSummaryCard';
import { CRM_LINKS } from '../constants/crmLinks';
import { VIEW } from '../hooks/useCrmQueries';

/** The CRM's home: the pipeline in figures, then customers, leads, and how it is all set up. */
export function CrmScreen() {
  const { t } = useTranslation();
  const title = t('modules.crm.title');
  const { can } = usePermissions();
  const { allowed, sections } = useHubSections(CRM_LINKS);
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll title={title}>
      {can(VIEW) && <PipelineSummaryCard />}
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
