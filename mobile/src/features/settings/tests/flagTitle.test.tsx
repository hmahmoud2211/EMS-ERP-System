import { renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { useModuleTitle } from '@/hooks/useModuleTitle';
import { I18nProvider } from '@/localization';

import { useFlagTitle } from '../hooks/useFlagTitle';

const wrapper = ({ children }: { children: ReactNode }) => (
  <I18nProvider language="en">{children}</I18nProvider>
);

describe('the names of modules and flags', () => {
  it('names a module by its id in snake case', async () => {
    const { result } = await renderHook(useModuleTitle, { wrapper });
    expect(result.current('attendance')).toBe('Attendance');
    expect(result.current('employee_services')).toBe('Employee services');
    expect(result.current('not_known_yet')).toBe('not_known_yet');
  });

  it.each([
    'attendance.location_check',
    'auth.biometric_unlock',
    'auth.employee_id_login',
    'documents.malware_scan',
    'module.employee_services',
    'notifications.email',
    'notifications.push',
  ])('has a name for the flag %s', async (key) => {
    const { result } = await renderHook(useFlagTitle, { wrapper });
    expect(result.current(key)).not.toBe(key);
    expect(result.current(key)).not.toContain('_');
  });
});
