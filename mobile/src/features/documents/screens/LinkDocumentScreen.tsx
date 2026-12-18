import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, ListGroup, ListItem } from '@/components';

import { useLinkDocumentScreen } from '../hooks/useLinkDocumentScreen';

/** A document of the library for a record, such as a customer's company profile, or a new one. */
export function LinkDocumentScreen() {
  const { t } = useTranslation();
  const { screen, control, source, upload } = useLinkDocumentScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="document_id"
        label={t('documents.document')}
        helper={t('documents.records.pickHelper')}
        source={source}
        required
      />
      {upload && (
        <ListGroup>
          <ListItem
            title={t('documents.records.uploadNew')}
            icon="upload-outline"
            onPress={upload}
          />
        </ListGroup>
      )}
    </FormScreen>
  );
}
