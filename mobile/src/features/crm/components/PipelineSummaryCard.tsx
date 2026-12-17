import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppCard, AppText, DetailRow, MeterBar, QueryState } from '@/components';
import { createStyles } from '@/theme';

import { usePipelineFigures } from '../hooks/usePipelineFigures';

/** The open pipeline in figures: how much there is in each stage, and what it is worth. */
export function PipelineSummaryCard() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { query, count, worth, expected, stages } = usePipelineFigures();
  return (
    <AppCard title={t('crm.widgets.open')}>
      {query.data ? (
        <>
          <AppText variant="display">{count}</AppText>
          {worth && <DetailRow label={t('crm.widgets.worth')} value={worth} />}
          {expected && <DetailRow label={t('crm.widgets.expected')} value={expected} />}
          {stages.map((stage) => (
            <View key={stage.key} style={styles.stage} accessible accessibilityLabel={stage.said}>
              <View style={styles.line}>
                <AppText variant="caption" style={styles.name}>
                  {stage.title}
                </AppText>
                <AppText variant="label">{stage.count}</AppText>
              </View>
              <MeterBar share={stage.share} />
            </View>
          ))}
        </>
      ) : (
        <QueryState query={query} />
      )}
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  stage: { gap: spacing.xs },
  line: { flexDirection: 'row', gap: spacing.sm },
  name: { flex: 1 },
}));
