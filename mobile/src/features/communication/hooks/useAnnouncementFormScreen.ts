import { router } from 'expo-router';
import { useMemo } from 'react';

import { ROUTES } from '@/config/routes';
import { useDepartmentSource } from '@/features/organizations';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';
import { filesAs } from '@/validation/uploads';

import { announcementsApi } from '../api/announcementsApi';
import { type AnnouncementValues, createAnnouncementSchema } from '../schemas/announcementSchema';
import {
  type AnnouncementBody,
  EMPTY_ANNOUNCEMENT,
  toAnnouncementBody,
  toAnnouncementValues,
} from '../utils/announcementValues';
import { AFTER_CHANGE, announcements, PUBLISH } from './useAnnouncementQueries';
import { useAnnouncementText } from './useAnnouncementText';

const WIDE_SCOPES: readonly (string | null)[] = ['all', 'organization'];
const toField = filesAs('files');
const send = {
  create: (body: AnnouncementBody, headers?: Record<string, string>) =>
    withRenamedFields(announcementsApi.create(body, headers), toField),
  update: (id: string, body: AnnouncementBody & { version: number }) =>
    withRenamedFields(announcementsApi.update(id, body), toField),
};

/** Writing an announcement, or correcting one. Whom it is for can't change once they were told;
 * the API says which departments the user may tell. */
export function useAnnouncementFormScreen() {
  const text = useAnnouncementText();
  const { scopeOf } = usePermissions();
  const everyone = WIDE_SCOPES.includes(scopeOf(PUBLISH));
  const { form, record, screen } = useRecordForm({
    param: 'announcementId',
    permissions: { create: PUBLISH, update: PUBLISH },
    useRecord: announcements.useOne,
    send,
    refresh: AFTER_CHANGE,
    schema: useMemo(() => createAnnouncementSchema(everyone), [everyone]),
    empty: EMPTY_ANNOUNCEMENT,
    toValues: toAnnouncementValues,
    toBody: toAnnouncementBody,
    apiFields: Object.keys(EMPTY_ANNOUNCEMENT) as (keyof AnnouncementValues)[],
    titles: {
      create: 'communication.new',
      update: 'communication.edit',
      created: 'communication.saved',
      saved: 'records.done.saved',
    },
    // A new one is published from its page, once it reads well.
    onSaved: ({ id }, created) =>
      created
        ? router.replace({ pathname: ROUTES.announcement, params: { announcementId: id } })
        : goBack(ROUTES.announcements),
  });
  return {
    screen,
    control: form.control,
    everyone,
    /** Whom it was published for, once it was. */
    told: record && record.status !== 'draft' ? text.audience(record) : null,
    departments: useDepartmentSource(),
    departmentLabel: record?.department ? text.audience(record) : null,
    today: useToday(),
  };
}
