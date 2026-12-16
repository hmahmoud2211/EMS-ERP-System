import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';

import type { ContractRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { PartCard } from './PartCard';
import { ContractStatusBadge } from './PartStatusBadge';
import { ProfileSection } from './ProfileSection';

export interface ContractsSectionProps extends PartLinks {
  contracts: readonly ContractRead[];
}

/** An employee's contracts as the API lists them, the latest first. */
export function ContractsSection({ contracts, onAdd, onEdit }: ContractsSectionProps) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  const day = (date: string | null) => date && format.calendarDate(date);
  return (
    <ProfileSection
      title={t('employees.contracts.title')}
      empty={t('employees.contracts.empty')}
      add={onAdd && { label: t('employees.contracts.add'), onPress: onAdd }}
    >
      {contracts.map((contract) => {
        const type = name(contract.employment_type.name_en, contract.employment_type.name_ar);
        return (
          <PartCard
            key={contract.id}
            title={type}
            badge={<ContractStatusBadge contract={contract} />}
            rows={[
              { label: t('employees.contracts.reference'), value: contract.reference, ltr: true },
              { label: t('employees.contracts.startsOn'), value: day(contract.starts_on) },
              {
                label: t('employees.contracts.endsOn'),
                value: day(contract.ends_on) ?? t('employees.contracts.openEnded'),
              },
              { label: t('employees.contracts.endedOn'), value: day(contract.ended_on) },
              { label: t('employees.contracts.probation'), value: day(contract.probation_ends_on) },
              {
                label: t('employees.contracts.notice'),
                value: contract.notice_days === null ? null : format.number(contract.notice_days),
              },
            ]}
            files={contract.files}
            edit={
              onEdit && {
                label: t('employees.contracts.editOf', { name: type }),
                onPress: () => onEdit(contract.id),
              }
            }
          />
        );
      })}
    </ProfileSection>
  );
}
