import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import type { StageRead } from '../api/setUpApi';
import { OUTCOME_LOOKS } from '../utils/looks';
import { SET_UP } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { useStagesQuery } from './useSetUpQueries';

/** The stages that opportunities go through, in their order (D-034). */
export function useStagesScreen() {
  const { t } = useTranslation();
  const text = useCrmText();
  const { can } = usePermissions();
  const allowed = can(SET_UP);
  const query = useStagesQuery(allowed);
  return {
    allowed,
    query: wholeListQuery(query, query.data ?? []),
    row: (stage: StageRead) => ({
      title: text.named(stage) ?? '',
      subtitle:
        stage.outcome === 'open'
          ? t('crm.stages.likely', { percent: text.percent(stage.probability) })
          : t(`crm.stages.meanings.${stage.outcome}`),
      icon: OUTCOME_LOOKS[stage.outcome].icon,
      inactive: !stage.active,
      open: () => router.push({ pathname: ROUTES.pipelineStage, params: { stageId: stage.id } }),
    }),
    create: {
      label: t('crm.stages.new'),
      onPress: () => router.push(ROUTES.newPipelineStage),
    },
  };
}
