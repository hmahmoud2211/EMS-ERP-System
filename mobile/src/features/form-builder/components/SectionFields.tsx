import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, ListGroup, ListItem, SectionHeader } from '@/components';
import { createStyles } from '@/theme';

import type { FormSectionView } from '../hooks/useFormVersionScreen';

/** One section of a form: its fields in order, and in a draft the ways to change it. */
export function SectionFields({ title, fields, edit, addField }: Omit<FormSectionView, 'key'>) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.section}>
      <SectionHeader
        title={title}
        action={edit && { label: t('formBuilder.editSection'), onPress: edit }}
      />
      <ListGroup>
        {fields.map(({ key, ...field }) => (
          <ListItem key={key} {...field} />
        ))}
      </ListGroup>
      {addField && (
        <AppButton
          label={t('formBuilder.newField')}
          icon="plus"
          onPress={addField}
          variant="secondary"
        />
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  section: { gap: spacing.sm },
}));
