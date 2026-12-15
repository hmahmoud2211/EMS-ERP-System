import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, SelectField, type SelectOption } from '@/components';

import type { FlagOption } from '../utils/flagChoices';

export interface FlagLevel {
  value: FlagOption;
  options: readonly SelectOption<FlagOption>[];
  onChange: (value: FlagOption) => void;
  disabled: boolean;
}

export interface FlagModel {
  key: string;
  title: string;
  /** "On" or "Off", as it applies to the organization now. */
  inEffect: string;
  organization: FlagLevel;
  /** The choice every organization inherits; only for an `all` grant. */
  deployment: FlagLevel | null;
}

/** One flag: what applies now, this organization's choice, and the deployment's for an `all` grant. */
export function FeatureFlagGroup({ flag }: { flag: FlagModel }) {
  const { t } = useTranslation();
  const level = (label: string, choice: FlagLevel) => (
    <SelectField
      variant="row"
      label={label}
      value={choice.value}
      options={choice.options}
      onChange={choice.onChange}
      disabled={choice.disabled}
    />
  );
  return (
    <ListGroup title={flag.title}>
      <ListItem title={t('settings.flags.inEffect')} value={flag.inEffect} />
      {level(t('settings.flags.organization'), flag.organization)}
      {flag.deployment && level(t('settings.flags.deployment'), flag.deployment)}
    </ListGroup>
  );
}
