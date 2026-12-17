import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { useLeavePoliciesScreen } from '../hooks/useLeavePoliciesScreen';

/** The rules of each type of leave, from one day to another. */
export function LeavePoliciesScreen() {
  const { t } = useTranslation();
  const { types, type, setType, row, ...list } = useLeavePoliciesScreen();
  return (
    <ListScreen
      {...list}
      title={t('leave.policies.title')}
      header={
        types.length > 1 ? (
          <FilterBar
            label={t('leave.fields.type')}
            options={types}
            value={type}
            onChange={setType}
          />
        ) : undefined
      }
      keyExtractor={(policy) => policy.id}
      renderItem={(policy) => <ListItem {...row(policy)} />}
      empty={{
        title: t('leave.policies.empty'),
        message: t('leave.policies.emptyMessage'),
        icon: 'tune-variant',
      }}
      twoLine
    />
  );
}
