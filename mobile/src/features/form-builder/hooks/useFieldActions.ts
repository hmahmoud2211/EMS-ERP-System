import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { leaveWithoutAsking } from '@/hooks/useDiscardGuard';
import { useRecordAction } from '@/hooks/useRecordAction';

import type { FormSectionData } from '../api/formsApi';
import type { useFormDraft } from './useFormDraft';

export interface DraftMoves {
  /** The form after each change, or null where it can't be made. */
  earlier: FormSectionData[] | null;
  later: FormSectionData[] | null;
  removed: FormSectionData[];
  /** Asked before removing. */
  confirm: { title: string; message: string; label: string };
}

/** Moves a field or a section of a draft one place, or removes it. */
export function useFieldActions(
  draft: ReturnType<typeof useFormDraft>,
  moves: DraftMoves | undefined,
): ActionItem[] {
  const { t } = useTranslation();
  const { run } = useRecordAction(draft.replace, draft.refresh);
  if (!moves) return [];
  const { earlier, later, removed, confirm } = moves;
  const move = (send: FormSectionData[]) => () => void run({ send, done: t('formBuilder.moved') });
  const remove = async () => {
    const worked = await run({
      send: removed,
      confirm: {
        title: confirm.title,
        message: confirm.message,
        confirmLabel: confirm.label,
        destructive: true,
      },
      done: t('formBuilder.removed'),
    });
    if (!worked || !router.canGoBack()) return;
    leaveWithoutAsking();
    router.back();
  };
  const items: (ActionItem | null)[] = [
    earlier && {
      key: 'earlier',
      label: t('formBuilder.moveEarlier'),
      icon: 'arrow-up',
      onPress: move(earlier),
    },
    later && {
      key: 'later',
      label: t('formBuilder.moveLater'),
      icon: 'arrow-down',
      onPress: move(later),
    },
    {
      key: 'remove',
      label: confirm.label,
      icon: 'delete-outline',
      destructive: true,
      onPress: () => void remove(),
    },
  ];
  return items.filter((item) => item !== null);
}
