import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, DetailRow, SectionHeader } from '@/components';
import { useFormatters } from '@/localization';

import type { PersonalDetailsRead } from '../api/profileApi';

export interface PersonalDetailsCardProps {
  details: PersonalDetailsRead;
  /** For whoever may change them; `label` says what, such as "Edit personal details". */
  edit?: { label: string; onPress: () => void };
  /** Shows the national ID in full, for whoever may see it and only when asked. */
  onReveal?: () => void;
}

/** The restricted details of an employee, or one's own. Of the national ID, only that there is
 * one. */
export function PersonalDetailsCard({ details, edit, onReveal }: PersonalDetailsCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { date_of_birth: birth, gender, marital_status: marital } = details;
  const recorded = details.has_national_id ? 'recorded' : 'notRecorded';
  return (
    <AppCard>
      <SectionHeader
        title={t('employees.personal.title')}
        action={
          edit && {
            label: t('actions.edit'),
            accessibilityLabel: edit.label,
            onPress: edit.onPress,
          }
        }
      />
      <DetailRow label={t('employees.personal.email')} value={details.personal_email} ltr />
      <DetailRow label={t('employees.personal.phone')} value={details.personal_phone} ltr />
      <DetailRow label={t('employees.personal.address')} value={details.home_address} />
      <DetailRow
        label={t('employees.personal.nationalId')}
        value={t(`employees.personal.${recorded}`)}
      />
      {details.has_national_id && onReveal && (
        <AppButton
          label={t('employees.reveal.nationalId')}
          icon="eye-outline"
          onPress={onReveal}
          variant="secondary"
        />
      )}
      <DetailRow
        label={t('employees.personal.birth')}
        value={birth && format.calendarDate(birth)}
      />
      <DetailRow
        label={t('employees.personal.gender')}
        value={gender && t(`employees.genders.${gender}`)}
      />
      <DetailRow
        label={t('employees.personal.maritalStatus')}
        value={marital && t(`employees.maritalStatuses.${marital}`)}
      />
      <DetailRow label={t('employees.personal.nationality')} value={details.nationality_code} ltr />
    </AppCard>
  );
}
