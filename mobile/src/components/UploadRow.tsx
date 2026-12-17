import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';
import type { UploadItem } from '@/utils/uploads';

import { AppButton } from './AppButton';
import { AppText } from './AppText';
import { FormErrorMessage } from './FormErrorMessage';
import { IconTile } from './IconTile';

export interface UploadRowProps {
  item: UploadItem;
  /** How much is sent, from 0 to 1. */
  progress: number;
  disabled?: boolean;
  onRetry: () => void;
  onRemove: () => void;
}

/** One file of an upload field: its name, how far it is, and what to do about it. */
export function UploadRow({ item, progress, disabled, onRetry, onRemove }: UploadRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  const sending = item.state === 'uploading';
  const share = format.number(progress, { style: 'percent', maximumFractionDigits: 0 });
  const detail = sending
    ? t('files.uploading', { share })
    : item.size !== null && format.fileSize(item.size);
  return (
    <View style={styles.row}>
      <IconTile icon="file-document-outline" />
      <View style={styles.text}>
        <AppText variant="bodyStrong" numberOfLines={2}>
          {item.name}
        </AppText>
        {detail ? (
          <AppText variant="caption" tone="secondary" accessibilityLiveRegion="polite">
            {detail}
          </AppText>
        ) : null}
        {item.problem ? <FormErrorMessage message={item.problem} /> : null}
        <View style={styles.actions}>
          {item.state === 'failed' && (
            <AppButton label={t('actions.retry')} onPress={onRetry} variant="tertiary" />
          )}
          <AppButton
            label={t('files.remove', { name: item.name })}
            onPress={onRemove}
            variant="tertiary"
            disabled={disabled}
          />
        </View>
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.md,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  text: { flex: 1, gap: spacing.xxs },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
