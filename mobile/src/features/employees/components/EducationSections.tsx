import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

import type { CertificationRead, QualificationRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { PartCard } from './PartCard';
import { CertificateStatusBadge } from './PartStatusBadge';
import { ProfileSection } from './ProfileSection';

export interface QualificationsSectionProps extends PartLinks {
  qualifications: readonly QualificationRead[];
}

/** An employee's degrees and diplomas, with their papers. */
export function QualificationsSection({
  qualifications,
  onAdd,
  onEdit,
}: QualificationsSectionProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  return (
    <ProfileSection
      title={t('employees.qualifications.title')}
      empty={t('employees.qualifications.empty')}
      add={onAdd && { label: t('employees.qualifications.add'), onPress: onAdd }}
    >
      {qualifications.map(({ id, title, level, institution, completed_year: year, files }) => (
        <PartCard
          key={id}
          title={title}
          rows={[
            {
              label: t('employees.qualifications.level'),
              value: t(`employees.qualificationLevels.${level}`),
            },
            { label: t('employees.qualifications.institution'), value: institution },
            {
              label: t('employees.qualifications.year'),
              value: year === null ? null : format.number(year, { useGrouping: false }),
            },
          ]}
          files={files}
          edit={
            onEdit && {
              label: t('employees.qualifications.editOf', { name: title }),
              onPress: () => onEdit(id),
            }
          }
        />
      ))}
    </ProfileSection>
  );
}

export interface CertificationsSectionProps extends PartLinks {
  certifications: readonly CertificationRead[];
}

/** An employee's certificates, saying which ran out or soon will. */
export function CertificationsSection({
  certifications,
  onAdd,
  onEdit,
}: CertificationsSectionProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const day = (date: string | null) => date && format.calendarDate(date);
  return (
    <ProfileSection
      title={t('employees.certifications.title')}
      empty={t('employees.certifications.empty')}
      add={onAdd && { label: t('employees.certifications.add'), onPress: onAdd }}
    >
      {certifications.map((certificate) => (
        <PartCard
          key={certificate.id}
          title={certificate.name}
          badge={<CertificateStatusBadge certificate={certificate} />}
          rows={[
            { label: t('employees.certifications.issuer'), value: certificate.issuer },
            {
              label: t('employees.certifications.number'),
              value: certificate.credential_number,
              ltr: true,
            },
            { label: t('employees.certifications.issuedOn'), value: day(certificate.issued_on) },
            { label: t('employees.certifications.expiresOn'), value: day(certificate.expires_on) },
          ]}
          files={certificate.files}
          edit={
            onEdit && {
              label: t('employees.certifications.editOf', { name: certificate.name }),
              onPress: () => onEdit(certificate.id),
            }
          }
        />
      ))}
    </ProfileSection>
  );
}
