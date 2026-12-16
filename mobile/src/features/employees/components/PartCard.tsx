import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import type { FileRead } from '@/api';
import { AppCard, DetailRow, FileRow, ListGroup, SectionHeader } from '@/components';

export interface PartRow {
  /** Translated. */
  label: string;
  /** Formatted already; a row without one is left out. */
  value: string | null | undefined;
  ltr?: boolean;
}

export interface PartCardProps {
  title: string;
  /** Where it stands, such as "Running" or "Expired". */
  badge?: ReactNode;
  rows: readonly PartRow[];
  files?: readonly FileRead[];
  /** For whoever may change it; `label` says which part, such as "Edit contract: Permanent". */
  edit?: { label: string; onPress: () => void };
  /** What else may be done with it, such as showing a number in full. */
  children?: ReactNode;
}

/** One part of an HR record, such as a contract: its name and status, what is recorded, and its
 * papers. */
export function PartCard({ title, badge, rows, files = [], edit, children }: PartCardProps) {
  const { t } = useTranslation();
  return (
    <AppCard>
      <SectionHeader
        title={title}
        action={
          edit && {
            label: t('actions.edit'),
            accessibilityLabel: edit.label,
            onPress: edit.onPress,
          }
        }
      />
      {badge}
      {rows.map((row) =>
        row.value ? (
          <DetailRow key={row.label} label={row.label} value={row.value} ltr={row.ltr} />
        ) : null,
      )}
      {files.length > 0 && (
        <DetailRow label={t('employees.parts.papers')}>
          <ListGroup>
            {files.map((file) => (
              <FileRow key={file.id} file={file} />
            ))}
          </ListGroup>
        </DetailRow>
      )}
      {children}
    </AppCard>
  );
}
