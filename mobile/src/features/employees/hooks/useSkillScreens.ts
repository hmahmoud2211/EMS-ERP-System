import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { useStatusActions } from '@/hooks/useStatusActions';
import { joinDetails, useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type SkillCreate, type SkillRead, skillsApi } from '../api/setupApi';
import { createSkillSchema, type SkillValues } from '../schemas/setupSchemas';
import { skills } from './useSetupQueries';

const MANAGE = 'employees.skills.manage';

/** The skills and specializations, for whoever may see HR records; each opens in its form. */
export function useSkillsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useRecordList<SkillRead>({
    view: 'employees.view',
    useList: skills.useList,
    describe: (skill) => ({
      title: name(skill.name_en, skill.name_ar),
      subtitle: joinDetails([skill.code, t(`employees.skillKinds.${skill.kind}`)]),
      inactive: skill.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.skill, param: 'skillId' },
    create: { permission: MANAGE, route: ROUTES.newSkill, label: 'employees.skillList.new' },
  });
}

const EMPTY: SkillValues = { code: '', name_en: '', name_ar: '', kind: 'skill' };

const toValues = (skill: SkillRead): SkillValues => ({
  code: skill.code,
  name_en: skill.name_en ?? '',
  name_ar: skill.name_ar ?? '',
  kind: skill.kind,
});

const toBody = (values: SkillValues): SkillCreate => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** A new skill or specialization, or one's name, kind, and status. */
export function useSkillFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.skills);
  const { form, record, screen } = useRecordForm({
    param: 'skillId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: skills.useOne,
    send: { create: skillsApi.create, update: skillsApi.update },
    refresh: [skills.keys.all],
    schema: createSkillSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof SkillValues)[],
    titles: {
      create: 'employees.skillList.new',
      update: 'employees.skillList.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: skillsApi,
    refresh: skills.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: done,
  });
  return { screen: { ...screen, actions }, control: form.control };
}
