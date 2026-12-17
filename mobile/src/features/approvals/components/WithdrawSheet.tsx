import { useTranslation } from 'react-i18next';

import { ReasonSheet, type ReasonSheetProps } from '@/components';

export type WithdrawSheetProps = Pick<
  ReasonSheetProps,
  'visible' | 'onClose' | 'onSubmit' | 'maxLength'
>;

/** Asks whether a request is withdrawn, with a comment for the people in its approval. */
export function WithdrawSheet(props: WithdrawSheetProps) {
  const { t } = useTranslation();
  return (
    <ReasonSheet
      {...props}
      title={t('approvals.withdraw.title')}
      message={t('approvals.withdraw.message')}
      label={t('approvals.fields.comment')}
      confirmLabel={t('approvals.actions.withdraw')}
      destructive
    />
  );
}
