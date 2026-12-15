import { useTranslation } from 'react-i18next';

import { ReasonSheet } from '@/components';

import type { Decision } from '../hooks/useTaskActions';

export interface DecisionSheetProps {
  /** The decision being made. */
  name: Decision;
  visible: boolean;
  onClose: () => void;
  onSubmit: (comment: string | null) => Promise<void>;
}

/** Confirms a decision with its comment: required for everything but approving. */
export function DecisionSheet({ name, ...sheet }: DecisionSheetProps) {
  const { t } = useTranslation();
  return (
    <ReasonSheet
      {...sheet}
      key={name}
      title={t(`approvals.decide.${name}.title`)}
      message={t(`approvals.decide.${name}.message`)}
      label={t('approvals.fields.comment')}
      required={name !== 'approve'}
      confirmLabel={t(`approvals.actions.${name}`)}
      destructive={name === 'reject'}
    />
  );
}
