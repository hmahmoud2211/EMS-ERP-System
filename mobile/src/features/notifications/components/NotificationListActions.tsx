import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton } from '@/components';
import { createStyles } from '@/theme';

export interface NotificationListActionsProps {
  /** Marks every notification as read; null while none is unread. */
  readAll: (() => void) | null;
  openPreferences: () => void;
}

/** What to do with the whole list: mark it read, or choose what arrives. */
export function NotificationListActions({
  readAll,
  openPreferences,
}: NotificationListActionsProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.row}>
      <AppButton
        label={t('notifications.preferences.open')}
        icon="tune-variant"
        onPress={openPreferences}
        variant="tertiary"
      />
      {readAll && (
        <AppButton
          label={t('notifications.readAll')}
          icon="check-all"
          onPress={readAll}
          variant="tertiary"
        />
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
