import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { resourceQueries } from '@/api';
import { useLocalizedName } from '@/localization';

import { employmentTypesApi, skillsApi } from '../api/setupApi';

export const employmentTypes = resourceQueries('employment-types', employmentTypesApi);
export const skills = resourceQueries('skills', skillsApi);

/** The active kinds of contracts to pick from, saying which need an end date. */
export function useEmploymentTypeSource() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useMemo(
    () =>
      employmentTypes.source(
        (type) => ({
          id: type.id,
          label: name(type.name_en, type.name_ar),
          description: type.requires_end_date ? t('employees.types.needsEnd') : undefined,
        }),
        { status: 'active' },
      ),
    [name, t],
  );
}

/** The active skills and specializations to pick from. */
export function useSkillSource() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useMemo(
    () =>
      skills.source(
        (skill) => ({
          id: skill.id,
          label: name(skill.name_en, skill.name_ar),
          description: t(`employees.skillKinds.${skill.kind}`),
        }),
        { status: 'active' },
      ),
    [name, t],
  );
}
