import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  DetailRow,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useSequenceScreen } from '../hooks/useSequenceScreen';

/** How one kind of document is numbered, and its next number. */
export function SequenceScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, actions, sequence } = useSequenceScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!sequence) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard title={t('settings.sequences.format')}>
        <DetailRow label={t('settings.sequences.prefix')} value={sequence.prefix} ltr />
        <DetailRow label={t('settings.sequences.padding')} value={sequence.padding} />
        <DetailRow label={t('settings.sequences.resets')} value={sequence.reset} />
        <DetailRow
          label={t(
            sequence.bySeries ? 'settings.sequences.looksLike' : 'settings.sequences.nextNumber',
          )}
          value={sequence.preview}
          ltr
        />
        {!sequence.customized && (
          <AppText tone="secondary">{t('settings.sequences.builtIn')}</AppText>
        )}
        {sequence.gapless && <AppText tone="secondary">{t('settings.sequences.gapless')}</AppText>}
      </AppCard>
      {sequence.bySeries && (
        <AppCard title={t('settings.sequences.series')}>
          {sequence.series.length === 0 && (
            <AppText tone="secondary">{t('settings.sequences.noSeries')}</AppText>
          )}
          {sequence.series.map((each) => (
            <DetailRow key={each.series} label={each.series} value={each.preview} ltr />
          ))}
        </AppCard>
      )}
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
