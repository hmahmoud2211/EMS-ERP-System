import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import type { SequenceRead } from '../api/sequencesApi';
import { useDocumentTypeTitle } from './useDocumentTypeTitle';
import { useSequencesQuery } from './useSettingsQueries';

/** Every kind of document the organization numbers, with what its next number looks like. */
export function useSequencesScreen() {
  const { t } = useTranslation();
  const title = useDocumentTypeTitle();
  const { can } = usePermissions();
  const allowed = can('settings.view');
  const query = useSequencesQuery(allowed);
  return {
    allowed,
    query: wholeListQuery<SequenceRead>(query, query.data ?? []),
    row: (sequence: SequenceRead) => ({
      title: title(sequence.document_type),
      subtitle: t(sequence.by_series ? 'settings.sequences.like' : 'settings.sequences.next', {
        number: sequence.preview,
      }),
      onPress: () =>
        router.push({
          pathname: ROUTES.documentSequence,
          params: { documentType: sequence.document_type },
        }),
    }),
  };
}
