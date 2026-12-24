import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, FormSection, ListGroup, ListItem, StatusBadge } from '@/components';

import { useSpecificationRows } from '../hooks/useSpecificationRows';
import type { ProductValues } from '../schemas/productSchema';
import { SpecificationFields } from './SpecificationFields';

/** A product's specifications in its form: each as a row that opens to be changed. */
export function SpecificationRows({ control }: { control: Control<ProductValues> }) {
  const { t } = useTranslation();
  const { rows, close, add } = useSpecificationRows(control);
  return (
    <FormSection title={t('inventory.specifications.title')}>
      {rows.map((row) =>
        row.opened ? (
          <SpecificationFields key={row.key} control={control} row={row} onClose={close} />
        ) : (
          <ListGroup key={row.key}>
            <ListItem
              title={row.title}
              subtitle={row.value}
              trailing={row.problem && <StatusBadge label={row.problem} tone="danger" />}
              accessibilityLabel={[row.title, row.value, row.problem]
                .filter(Boolean)
                .join(t('app.listSeparator'))}
              accessibilityHint={t('inventory.specifications.openHint')}
              onPress={row.open}
            />
          </ListGroup>
        ),
      )}
      {add && (
        <AppButton
          label={t('inventory.specifications.add')}
          icon="plus"
          onPress={add}
          variant="secondary"
        />
      )}
    </FormSection>
  );
}
