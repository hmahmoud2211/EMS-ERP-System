import { useTranslation } from 'react-i18next';

import { AppButton, EmptyState } from '@/components';

import type { RevisionRead } from '../api/salesApi';
import { type BillEditing, BillSection } from './BillSection';
import { RevisionTotals } from './RevisionTotals';
import { RevisionTerms } from './RevisionTerms';

export interface RevisionViewProps {
  revision: RevisionRead;
  /** While the revision may change: its parts open their forms, and sections can be added. */
  editing: (BillEditing & { onAddSection: () => void }) | null;
}

/** A revision's totals, its bill of quantities section by section, and its terms. */
export function RevisionView({ revision, editing }: RevisionViewProps) {
  const { t } = useTranslation();
  const costs = revision.cost_total !== undefined;
  return (
    <>
      <RevisionTotals revision={revision} />
      {revision.sections.length === 0 && (
        <EmptyState
          icon="file-document-outline"
          title={t('sales.bill.empty')}
          message={editing ? t('sales.bill.emptyHint') : undefined}
        />
      )}
      {revision.sections.map((section) => (
        <BillSection
          key={section.id}
          section={section}
          currency={revision.currency_code}
          costs={costs}
          editing={editing}
        />
      ))}
      {editing && (
        <AppButton
          label={t('sales.sections.new')}
          icon="plus"
          variant="secondary"
          onPress={editing.onAddSection}
        />
      )}
      <RevisionTerms revision={revision} />
    </>
  );
}
