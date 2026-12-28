import { useTranslation } from 'react-i18next';

import { FormRadioGroup, FormRecordPicker, NoticeCard } from '@/components';

import type { useProjectStartScreen } from '../hooks/useProjectStartScreen';

export type ProjectSourceProps = Pick<
  ReturnType<typeof useProjectStartScreen>,
  'control' | 'fromContract' | 'sources' | 'contract' | 'customers' | 'started'
>;

/** What a new project comes from: a contract, which says whose it is, or none, and then perhaps
 * a customer. */
export function ProjectSource({
  control,
  fromContract,
  sources,
  contract,
  customers,
  started,
}: ProjectSourceProps) {
  const { t } = useTranslation();
  return (
    <>
      {sources && (
        <FormRadioGroup
          control={control}
          name="source"
          label={t('projects.start.from')}
          options={sources}
        />
      )}
      {fromContract && (
        <FormRecordPicker
          {...contract}
          control={control}
          name="contract_id"
          label={t('projects.fields.contract')}
          required
        />
      )}
      {started && (
        <NoticeCard
          title={t('projects.start.startedTitle')}
          message={t('projects.start.started', { number: started.number })}
          action={{ label: t('projects.start.open'), onPress: started.onOpen }}
        />
      )}
      {!fromContract && customers && (
        <FormRecordPicker
          control={control}
          name="customer_id"
          label={t('projects.fields.customer')}
          helper={t('projects.fields.customerHelper')}
          source={customers}
        />
      )}
    </>
  );
}
