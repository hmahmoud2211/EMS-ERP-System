import { useTranslation } from 'react-i18next';

import { AppButton, StatusBadge } from '@/components';
import { isolateLtr } from '@/localization';

import type { BankAccountRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { PartCard } from './PartCard';
import { ProfileSection } from './ProfileSection';

export interface BankAccountsSectionProps extends PartLinks {
  accounts: readonly BankAccountRead[];
  /** Shows a number in full, for whoever may see it and only when asked. */
  onReveal?: (id: string) => void;
}

/** Where an employee is paid, the primary account first. Of each number, only how it ends. */
export function BankAccountsSection({
  accounts,
  onAdd,
  onEdit,
  onReveal,
}: BankAccountsSectionProps) {
  const { t } = useTranslation();
  return (
    <ProfileSection
      title={t('employees.bank.title')}
      empty={t('employees.bank.empty')}
      add={onAdd && { label: t('employees.bank.add'), onPress: onAdd }}
    >
      {accounts.map((account) => (
        <PartCard
          key={account.id}
          title={account.bank_name}
          badge={
            account.is_primary && (
              <StatusBadge label={t('employees.bank.primary')} tone="success" icon="check" />
            )
          }
          rows={[
            { label: t('employees.bank.holder'), value: account.holder_name },
            {
              label: t(`employees.numberTypes.${account.number_type}`),
              value: account.number_ending
                ? t('employees.bank.ending', { ending: isolateLtr(account.number_ending) })
                : t('employees.bank.hidden'),
            },
            { label: t('employees.bank.swift'), value: account.swift_code, ltr: true },
            { label: t('employees.bank.currency'), value: account.currency_code, ltr: true },
          ]}
          edit={
            onEdit && {
              label: t('employees.bank.editOf', { name: account.bank_name }),
              onPress: () => onEdit(account.id),
            }
          }
        >
          {onReveal && (
            <AppButton
              label={t('employees.reveal.number')}
              icon="eye-outline"
              onPress={() => onReveal(account.id)}
              variant="secondary"
            />
          )}
        </PartCard>
      ))}
    </ProfileSection>
  );
}
