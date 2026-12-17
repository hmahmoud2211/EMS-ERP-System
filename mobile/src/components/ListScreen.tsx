import { AccessDeniedScreen } from './AccessDeniedScreen';
import { ActionBar } from './ActionBar';
import { AppButton } from './AppButton';
import { DataList, type DataListProps } from './DataList';
import { ScreenContainer } from './ScreenContainer';

export interface ListScreenProps<Item> extends DataListProps<Item> {
  /** Translated. */
  title: string;
  /** The user's grant to see the list; without it the screen says so and sends nothing. */
  allowed: boolean;
  /** The one way to add a record, shown only with the grant to. */
  create?: { label: string; onPress: () => void } | null;
}

/**
 * A screen that is one server-paged list (Rule §19): access denied, or the list with its search
 * and every state, and "New …" in the footer when the user may add one.
 */
export function ListScreen<Item>({ title, allowed, create, ...list }: ListScreenProps<Item>) {
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer
      title={title}
      list
      footer={
        create && (
          <ActionBar>
            <AppButton label={create.label} icon="plus" onPress={create.onPress} />
          </ActionBar>
        )
      }
    >
      <DataList {...list} />
    </ScreenContainer>
  );
}
