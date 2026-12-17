import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

import { AppText } from './AppText';

/** How many records a list has, or a search found, where the API counts them. */
export function ListCount({ total, filtered }: { total: number; filtered: boolean }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const count = format.number(total);
  return (
    <AppText variant="caption" tone="secondary" accessibilityLiveRegion="polite">
      {t(filtered ? 'states.found' : 'states.total', { count })}
    </AppText>
  );
}
