import type { AppIconName } from '@/components';
import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';
import type { TranslationKey } from '@/localization';

import type { CrmListId } from '../api/setUpApi';

const VIEW = ['crm.view'];
const SET_UP = ['crm.pipeline.manage'];
const CREATE = ['crm.create'];

interface CrmListText {
  title: TranslationKey;
  add: TranslationKey;
  edit: TranslationKey;
  empty: TranslationKey;
  icon: AppIconName;
}

/** The short lists that the organization sets up, each in the same two screens. */
export const CRM_LIST_TEXTS: Record<CrmListId, CrmListText> = {
  segments: {
    title: 'crm.lists.segments.title',
    add: 'crm.lists.segments.new',
    edit: 'crm.lists.segments.edit',
    empty: 'crm.lists.segments.empty',
    icon: 'shape-outline',
  },
  sources: {
    title: 'crm.lists.sources.title',
    add: 'crm.lists.sources.new',
    edit: 'crm.lists.sources.edit',
    empty: 'crm.lists.sources.empty',
    icon: 'bullhorn-outline',
  },
  reasons: {
    title: 'crm.lists.reasons.title',
    add: 'crm.lists.reasons.new',
    edit: 'crm.lists.reasons.edit',
    empty: 'crm.lists.reasons.empty',
    icon: 'close-circle-outline',
  },
};

export const CRM_LIST_IDS = Object.keys(CRM_LIST_TEXTS) as CrmListId[];

/** What the module has, then how it is set up. */
export const CRM_LINKS: readonly HubLink[] = [
  {
    key: 'customers',
    group: 'crm.hub.work',
    title: 'crm.customers.title',
    route: ROUTES.customers,
    icon: 'handshake-outline',
    permissions: VIEW,
  },
  {
    key: 'leads',
    group: 'crm.hub.work',
    title: 'crm.leads.title',
    route: ROUTES.leads,
    icon: 'star-outline',
    permissions: VIEW,
  },
  {
    key: 'pipeline',
    group: 'crm.hub.work',
    title: 'crm.pipeline.title',
    route: ROUTES.pipeline,
    icon: 'view-column-outline',
    permissions: VIEW,
  },
  {
    key: 'activities',
    group: 'crm.hub.work',
    title: 'crm.activities.title',
    route: ROUTES.crmActivities,
    icon: 'calendar-clock-outline',
    permissions: VIEW,
  },
  {
    key: 'stages',
    group: 'crm.hub.setUp',
    title: 'crm.stages.title',
    route: ROUTES.pipelineStages,
    icon: 'timeline-clock-outline',
    permissions: SET_UP,
  },
  {
    key: 'importCustomers',
    group: 'crm.hub.setUp',
    title: 'crm.import.title',
    route: ROUTES.importCustomers,
    icon: 'upload-outline',
    permissions: CREATE,
  },
  ...CRM_LIST_IDS.map((list) => ({
    key: list,
    group: 'crm.hub.setUp' as const,
    title: CRM_LIST_TEXTS[list].title,
    route: ROUTES.crmList,
    params: { list },
    icon: CRM_LIST_TEXTS[list].icon,
    permissions: SET_UP,
  })),
];
