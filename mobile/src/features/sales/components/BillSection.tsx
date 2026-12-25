import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { LineRead, SectionRead } from '../api/salesApi';
import { useSalesText } from '../hooks/useSalesText';

/** Where the bill of quantities may still change: what a press on each part opens. */
export interface BillEditing {
  onSection: (sectionId: string) => void;
  onLine: (lineId: string) => void;
  onAddLine: (sectionId: string) => void;
}

export interface BillSectionProps {
  section: SectionRead;
  currency: string;
  /** Lines carry their costs: shown, or said to be missing. */
  costs: boolean;
  editing: BillEditing | null;
}

/** A section of a bill of quantities: its lines, each with what it comes to, then its subtotal. */
export function BillSection({ section, currency, costs, editing }: BillSectionProps) {
  const { t } = useTranslation();
  const text = useSalesText();
  const money = (amount: string) => text.money(amount, currency);
  const costOf = (line: LineRead) =>
    line.cost_amount
      ? t('sales.lines.cost', { amount: money(line.cost_amount) })
      : t('sales.lines.noCost');
  return (
    <ListGroup title={text.section(section)}>
      {section.lines.map((line) => (
        <ListItem
          key={line.id}
          title={line.description}
          subtitle={joinDetails([
            text.kind(line.kind),
            line.product?.number,
            text.measure(line, currency),
          ])}
          meta={costs ? costOf(line) : undefined}
          value={money(line.amount)}
          icon={null}
          onPress={editing ? () => editing.onLine(line.id) : undefined}
        />
      ))}
      {section.lines.length === 0 && <ListItem title={t('sales.sections.noLines')} icon={null} />}
      <ListItem title={t('sales.sections.subtotal')} value={money(section.subtotal)} icon={null} />
      {editing && (
        <ListItem
          title={t('sales.lines.new')}
          icon="plus"
          onPress={() => editing.onAddLine(section.id)}
        />
      )}
      {editing && (
        <ListItem
          title={t('sales.sections.edit')}
          icon="pencil-outline"
          onPress={() => editing.onSection(section.id)}
        />
      )}
    </ListGroup>
  );
}
