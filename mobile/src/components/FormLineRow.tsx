import { useTranslation } from 'react-i18next';

import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';
import { StatusBadge } from './StatusBadge';

export interface FormLineText {
  /** What the line is about, or, translated, that it isn't known yet. */
  title: string;
  /** Formatted already, such as "12 m". */
  quantity?: string;
  details?: string;
}
export interface FormLineRowProps extends FormLineText {
  /** Something in it is missing or wrong. */
  invalid: boolean;
  onPress: () => void;
}

/** A form's line that isn't open (`FormLines`): what it says, or that it is incomplete. */
export function FormLineRow({ title, quantity, details, invalid, onPress }: FormLineRowProps) {
  const { t } = useTranslation();
  const problem = invalid && t('lines.incomplete');
  return (
    <ListGroup>
      <ListItem
        title={title}
        subtitle={details}
        value={problem ? undefined : quantity}
        trailing={problem && <StatusBadge label={problem} tone="danger" />}
        accessibilityLabel={[title, quantity, details, problem]
          .filter(Boolean)
          .join(t('app.listSeparator'))}
        accessibilityHint={t('lines.openHint')}
        onPress={onPress}
      />
    </ListGroup>
  );
}
