import { useTranslation } from 'react-i18next';

import { AppText, FormScreen } from '@/components';

import type { CountRead } from '../api/stockControlApi';
import { useCountAdditionForm } from '../hooks/useCountAdditionForm';
import { useStockText } from '../hooks/useStockText';
import { LineProductFields } from './LineProductFields';
import { LineQuantityFields } from './LineQuantityFields';

/** Something that was found where the count doesn't have it: what it is, where, and how much. */
export function CountAdditionForm({ count }: { count: CountRead }) {
  const { t } = useTranslation();
  const text = useStockText();
  const { screen, line } = useCountAdditionForm(count);
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">
        {t('inventory.counts.addIntro', { warehouse: text.named(count.warehouse) })}
      </AppText>
      <LineProductFields {...line} />
      <LineQuantityFields {...line} />
    </FormScreen>
  );
}
