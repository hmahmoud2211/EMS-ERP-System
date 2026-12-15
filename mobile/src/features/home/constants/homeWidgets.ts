import type { ComponentType } from 'react';

import { OrganizationWidget } from '../components/OrganizationWidget';
import { ProfileWidget } from '../components/ProfileWidget';
import { SecurityWidget } from '../components/SecurityWidget';
import type { WidgetRequirement } from '../utils/widgetAccess';

export interface HomeWidget {
  id: string;
  requires?: WidgetRequirement;
  Component: ComponentType;
}

/**
 * Home's widgets, in order (Rule §4, D-083): an allowlist, each shown only when the user meets
 * its requirement. Later phases add theirs here; Phase 10 lets users choose and order them.
 */
export const HOME_WIDGETS: readonly HomeWidget[] = [
  { id: 'profile', Component: ProfileWidget },
  { id: 'security', Component: SecurityWidget },
  {
    id: 'organization',
    requires: { permissions: { anyOf: ['users.view', 'organizations.view', 'employees.view'] } },
    Component: OrganizationWidget,
  },
];
