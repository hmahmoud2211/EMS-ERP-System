import { View } from 'react-native';
import { useTranslation } from 'react-i18next';

import { AppSwitch, SelectField, type SelectOption } from '@/components';
import { createStyles } from '@/theme';

import type { DataScope } from '../api/accessApi';
import { joinDetails } from '@/localization';

export interface PermissionRowModel {
  code: string;
  /** Translated: what the permission allows. */
  title: string;
  sensitive: boolean;
  granted: boolean;
  toggle: (on: boolean) => void;
  /** How far a granted permission reaches; null when it has no reach. */
  reach: DataScope | null;
  setReach: (reach: DataScope) => void;
}

export interface PermissionRowProps {
  row: PermissionRowModel;
  reaches: readonly SelectOption<DataScope>[];
}

/** A permission in the role editor: on or off, then how far it reaches. */
export function PermissionRow({ row, reaches }: PermissionRowProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const detail = row.sensitive ? joinDetails([row.code, t('access.editor.sensitive')]) : row.code;
  return (
    <View style={styles.row}>
      <AppSwitch
        label={row.title}
        description={detail}
        value={row.granted}
        onValueChange={row.toggle}
      />
      {row.reach !== null && (
        <SelectField
          variant="row"
          label={t('access.editor.reach')}
          value={row.reach}
          options={reaches}
          onChange={row.setReach}
        />
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { gap: spacing.xs, paddingVertical: spacing.sm },
}));
