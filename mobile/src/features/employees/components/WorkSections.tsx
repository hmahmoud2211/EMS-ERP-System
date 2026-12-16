import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { EmployeeSkillRead, ExperienceRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { PartCard } from './PartCard';
import { ProfileSection } from './ProfileSection';

export interface ExperiencesSectionProps extends PartLinks {
  experiences: readonly ExperienceRead[];
}

/** Where an employee worked before, the latest first. */
export function ExperiencesSection({ experiences, onAdd, onEdit }: ExperiencesSectionProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  return (
    <ProfileSection
      title={t('employees.experiences.title')}
      empty={t('employees.experiences.empty')}
      add={onAdd && { label: t('employees.experiences.add'), onPress: onAdd }}
    >
      {experiences.map((experience) => (
        <PartCard
          key={experience.id}
          title={experience.job_title}
          rows={[
            { label: t('employees.experiences.employer'), value: experience.employer },
            {
              label: t('employees.experiences.from'),
              value: format.calendarDate(experience.starts_on),
            },
            {
              label: t('employees.experiences.to'),
              value: experience.ends_on
                ? format.calendarDate(experience.ends_on)
                : t('employees.experiences.now'),
            },
            { label: t('employees.experiences.summary'), value: experience.summary },
          ]}
          edit={
            onEdit && {
              label: t('employees.experiences.editOf', { name: experience.job_title }),
              onPress: () => onEdit(experience.id),
            }
          }
        />
      ))}
    </ProfileSection>
  );
}

export interface SkillsSectionProps extends PartLinks {
  skills: readonly EmployeeSkillRead[];
}

/** What an employee can do, and how well. */
export function SkillsSection({ skills, onAdd, onEdit }: SkillsSectionProps) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return (
    <ProfileSection
      title={t('employees.skills.title')}
      empty={t('employees.skills.empty')}
      add={onAdd && { label: t('employees.skills.add'), onPress: onAdd }}
    >
      {skills.length > 0 && (
        <ListGroup>
          {skills.map(({ id, skill, level }) => (
            <ListItem
              key={id}
              title={name(skill.name_en, skill.name_ar)}
              subtitle={joinDetails([
                t(`employees.skillKinds.${skill.kind}`),
                level && t(`employees.skillLevels.${level}`),
              ])}
              onPress={onEdit && (() => onEdit(id))}
            />
          ))}
        </ListGroup>
      )}
    </ProfileSection>
  );
}
