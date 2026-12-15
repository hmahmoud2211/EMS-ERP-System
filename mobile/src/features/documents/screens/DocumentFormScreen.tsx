import { FormScreen } from '@/components';

import { DocumentFields } from '../components/DocumentFields';
import { useDocumentFormScreen } from '../hooks/useDocumentFormScreen';

/** A new document, or a document's details: the route says which (`/upload` or `/edit`). */
export function DocumentFormScreen() {
  const { screen, fields } = useDocumentFormScreen();
  return (
    <FormScreen {...screen}>
      <DocumentFields {...fields} />
    </FormScreen>
  );
}
