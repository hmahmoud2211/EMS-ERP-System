import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppTabs,
  FilterBar,
  FloatingActionButton,
  ScreenContainer,
} from '@/components';

import { PipelineBoard } from '../components/PipelineBoard';
import { PipelineCalendar } from '../components/PipelineCalendar';
import { PipelineList } from '../components/PipelineList';
import { usePipelineScreen } from '../hooks/usePipelineScreen';

/** What may be sold, three ways: by stage, in a list, and by the day it is expected to close. */
export function PipelineScreen() {
  const { t } = useTranslation();
  const title = t('crm.pipeline.title');
  const { allowed, tabs, owner, filters, stage, showStage, refresh, create } = usePipelineScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  const board = tabs.value === 'board';
  return (
    <ScreenContainer
      title={title}
      scroll={board}
      onRefresh={refresh}
      floating={create && <FloatingActionButton {...create} />}
    >
      <AppTabs {...tabs} />
      {owner && <FilterBar {...owner} />}
      {board && <PipelineBoard filters={filters} showStage={showStage} />}
      {tabs.value === 'list' && <PipelineList filters={filters} stage={stage} />}
      {tabs.value === 'calendar' && <PipelineCalendar filters={filters} />}
    </ScreenContainer>
  );
}
