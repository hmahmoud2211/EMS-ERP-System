import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppCard, LtrText, NoticeCard } from '@/components';
import { createStyles } from '@/theme';

export interface RecoveryCodesCardProps {
  codes: readonly string[];
  onShare: () => void;
  onDone: () => void;
}

/** New recovery codes, shown this once (SECURITY §3.2): each signs in one time without the app. */
export function RecoveryCodesCard({ codes, onShare, onDone }: RecoveryCodesCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <>
      <NoticeCard
        tone="warning"
        title={t('security.codes.title')}
        message={t('security.codes.message')}
      />
      <AppCard title={t('security.codes.listTitle')}>
        <View style={styles.codes}>
          {codes.map((code) => (
            <LtrText key={code} variant="bodyStrong" selectable style={styles.code}>
              {code}
            </LtrText>
          ))}
        </View>
        <AppButton
          label={t('security.codes.share')}
          onPress={onShare}
          variant="secondary"
          icon="share-variant"
        />
      </AppCard>
      <AppButton label={t('security.codes.done')} onPress={onDone} />
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  codes: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  code: { minWidth: '45%' },
}));
