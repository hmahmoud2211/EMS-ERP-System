import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppAvatar, AppIcon, AppText, HeroCard, LtrText, PressableScale } from '@/components';
import { createStyles, useTheme } from '@/theme';

interface AccountCardProps {
  name: string;
  email: string;
  onPress: () => void;
}

/** Who is signed in, at the top of Profile; opens their details. */
export function AccountCard({ name, email, onPress }: AccountCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { hero } = useTheme();
  return (
    <PressableScale
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={t('more.profileLabel', { name })}
    >
      <HeroCard>
        <View style={styles.row}>
          <AppAvatar name={name} size="lg" />
          <View style={styles.names}>
            <AppText variant="title" style={styles.name} numberOfLines={2}>
              {name}
            </AppText>
            <LtrText variant="caption" style={styles.email} numberOfLines={1}>
              {email}
            </LtrText>
          </View>
          <AppIcon name="chevron-right" color={hero.textMuted} />
        </View>
      </HeroCard>
    </PressableScale>
  );
}

const useStyles = createStyles(({ hero, spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.lg },
  names: { flex: 1, gap: spacing.xxs },
  name: { color: hero.text },
  email: { color: hero.textMuted },
}));
