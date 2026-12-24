import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  AppButton,
  AppText,
  BottomSheet,
  FormErrorMessage,
  FormRadioGroup,
  FormTextField,
} from '@/components';
import { isolateLtr, joinDetails } from '@/localization';
import { createStyles } from '@/theme';

import type { CountLine } from '../api/stockControlApi';
import { useCountForm } from '../hooks/useCountForm';
import { useStockText } from '../hooks/useStockText';

export interface CountSheetProps {
  countId: string;
  /** The place that is being counted; the sheet is closed without one. */
  line: CountLine | null;
  onClose: () => void;
}

function CountFields({ countId, line, onClose }: CountSheetProps & { line: CountLine }) {
  const { t } = useTranslation();
  const styles = useStyles();
  const text = useStockText();
  const { control, formError, saving, save, serial } = useCountForm(countId, line, onClose);
  return (
    <View style={styles.body}>
      <AppText tone="secondary">
        {joinDetails([text.place(line.location), text.label(line.lot_number, line.serial_number)])}
      </AppText>
      {serial ? (
        <FormRadioGroup
          control={control}
          name="quantity"
          label={t('inventory.counts.isThere')}
          options={[
            { value: '1', label: t('inventory.counts.there') },
            { value: '0', label: t('inventory.counts.missing') },
          ]}
          required
        />
      ) : (
        <FormTextField
          control={control}
          name="quantity"
          label={t('inventory.lines.quantity', { unit: isolateLtr(line.product.unit.code) })}
          helper={t('inventory.counts.quantityHelper')}
          keyboardType="decimal-pad"
          onSubmitEditing={save}
          required
          ltr
        />
      )}
      {formError ? <FormErrorMessage message={formError} /> : null}
      <AppButton label={t('actions.save')} onPress={save} loading={saving} />
    </View>
  );
}

/** Counting one place: how many are there, or whether the one item is. What the ledger expects
 * isn't shown, so nobody counts to it. */
export function CountSheet({ line, ...props }: CountSheetProps) {
  const text = useStockText();
  return (
    <BottomSheet
      visible={line !== null}
      onClose={props.onClose}
      title={line ? text.named(line.product) : ''}
    >
      {line && <CountFields key={line.id} {...props} line={line} />}
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
