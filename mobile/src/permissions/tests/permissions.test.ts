import { syntheticBootstrap } from '@tests/utils/bootstrap';

import type { ModuleEntry } from '@/config/modules';

import {
  accessibleModules,
  canOpenModule,
  hasAllPermissions,
  hasAnyPermission,
  hasPermission,
  meetsRequirement,
} from '..';

const granted = { 'users.view': 'organization', 'users.create': 'organization' };

describe('permission checks', () => {
  it('needs the exact permission', () => {
    expect(hasPermission(granted, 'users.view')).toBe(true);
    expect(hasPermission(granted, 'users.update')).toBe(false);
    expect(hasPermission(granted, 'users')).toBe(false);
  });

  it('never grants an object’s built-in properties', () => {
    expect(hasPermission(granted, 'constructor')).toBe(false);
    expect(hasPermission(granted, '__proto__')).toBe(false);
  });

  it('combines permissions with any-of and all-of', () => {
    expect(hasAnyPermission(granted, ['roles.view', 'users.view'])).toBe(true);
    expect(hasAnyPermission(granted, [])).toBe(false);
    expect(hasAllPermissions(granted, ['users.view', 'users.create'])).toBe(true);
    expect(hasAllPermissions(granted, ['users.view', 'roles.view'])).toBe(false);
  });

  it('meets a requirement only when every part of it is met', () => {
    expect(meetsRequirement(granted, {})).toBe(true);
    expect(
      meetsRequirement(granted, { permission: 'users.view', anyOf: ['x', 'users.create'] }),
    ).toBe(true);
    expect(meetsRequirement(granted, { permission: 'users.view', allOf: ['roles.view'] })).toBe(
      false,
    );
    expect(meetsRequirement(granted, { anyOf: ['roles.view'] })).toBe(false);
  });
});

function entry(overrides: Partial<ModuleEntry>): ModuleEntry {
  return {
    id: 'users',
    titleKey: 'nav.tabs.home',
    aboutKey: 'work.emptyMessage',
    icon: 'view-grid-outline',
    route: '/home',
    entryPermissions: ['users.view'],
    category: 'people',
    order: 10,
    placement: 'work',
    ...overrides,
  };
}

describe('module access (MODULE_REGISTRY §1)', () => {
  const access = syntheticBootstrap({
    modules: ['users', 'audit', 'projects'],
    feature_flags: { 'module.projects': false },
    permissions: {
      'users.view': 'organization',
      'audit.view': 'organization',
      'projects.view': 'own',
    },
  });

  it('needs the module enabled, its flag on, and an entry permission', () => {
    expect(canOpenModule(entry({}), access)).toBe(true);
    expect(canOpenModule(entry({ id: 'crm' }), access)).toBe(false);
    expect(canOpenModule(entry({ entryPermissions: ['users.create'] }), access)).toBe(false);
    expect(canOpenModule(entry({ id: 'projects', featureFlag: 'module.projects' }), access)).toBe(
      false,
    );
    expect(canOpenModule(entry({ id: 'projects', featureFlag: 'module.missing' }), access)).toBe(
      false,
    );
  });

  it('lists one place’s modules by category, then order', () => {
    const entries = [
      entry({ id: 'audit', entryPermissions: ['audit.view'], category: 'insights', order: 10 }),
      entry({ id: 'users', category: 'people', order: 20 }),
      entry({ id: 'audit', entryPermissions: ['audit.view'], category: 'people', order: 10 }),
      entry({ id: 'users', placement: 'admin' }),
    ];

    const listed = accessibleModules(entries, access, 'work');

    expect(listed.map((e) => [e.category, e.order])).toEqual([
      ['people', 10],
      ['people', 20],
      ['insights', 10],
    ]);
  });
});
