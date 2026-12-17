import { useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';

import type { CrmListId, EntryRead } from '../api/setUpApi';
import { CRM_LIST_IDS, CRM_LIST_TEXTS } from '../constants/crmLinks';
import { SET_UP } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { crmLists } from './useSetUpQueries';

/** Which of the short lists the route names. */
export function useCrmListParam(): CrmListId {
  const { list } = useLocalSearchParams<{ list: string }>();
  return CRM_LIST_IDS.find((id) => id === list) ?? 'segments';
}

/** Segments, lead sources, or reasons for losing: what records choose from. */
export function useCrmListScreen() {
  const text = useCrmText();
  const list = useCrmListParam();
  const texts = CRM_LIST_TEXTS[list];
  const screen = useRecordList<EntryRead>({
    view: SET_UP,
    useList: crmLists[list].useList,
    describe: (entry) => ({
      title: text.named(entry) ?? '',
      subtitle: '',
      inactive: !entry.active,
    }),
    open: {
      permission: SET_UP,
      route: ROUTES.crmListEntry,
      params: { list },
      param: 'entryId',
    },
    create: {
      permission: SET_UP,
      route: ROUTES.newCrmListEntry,
      params: { list },
      label: texts.add,
    },
  });
  return { ...screen, texts };
}
