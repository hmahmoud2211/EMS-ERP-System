import { router } from 'expo-router';
import { useEffect, useEffectEvent, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiProblemMessage } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDiscardGuard } from '@/hooks/useDiscardGuard';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { profileApi } from '../api/profileApi';
import { toOnboardingBody } from '../utils/onboardingBody';
import { useEmployeeFields } from './useEmployeeFields';
import { directory, employees } from './useEmployeeQueries';
import { type OnboardingStep, useOnboardingForms } from './useOnboardingForms';
import { useEmploymentTypeSource } from './useSetupQueries';

const ALL_STEPS: readonly OnboardingStep[] = ['employee', 'contract', 'personal', 'contacts'];
const WITHOUT_PERSONAL: readonly OnboardingStep[] = ['employee', 'contract'];

/**
 * Somebody who joins (Workflow D, step D1): their record, their contract, and, for whoever may
 * record them, their restricted details and emergency contacts. Nothing is recorded until the last
 * step sends it all, as one.
 */
export function useOnboardingScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const withPersonal = can('employees.personal_details.manage');
  const steps = withPersonal ? ALL_STEPS : WITHOUT_PERSONAL;
  const forms = useOnboardingForms();
  const [current, setCurrent] = useState(0);
  const [formError, setFormError] = useState<string | null>(null);
  const create = useStepUpMutation(profileApi.onboard, [employees.keys.all, directory.keys.all]);
  // The last step may send the user back to one the API, or the check of them all, found wrong.
  const showWrong = useEffectEvent((step: OnboardingStep | undefined) => {
    if (step) forms[step].showWrong();
  });
  const shown = steps[current];
  useEffect(() => showWrong(shown), [shown]);
  const letGo = useDiscardGuard(steps.some((step) => forms[step].touched));

  const finish = async () => {
    // Each step's values as its form gives them: once they are right.
    const employee = await forms.employee.check();
    const contract = await forms.contract.check();
    const personal = await forms.personal.check();
    const contacts = await forms.contacts.check();
    if (!employee) return setCurrent(steps.indexOf('employee'));
    if (!contract) return setCurrent(steps.indexOf('contract'));
    if (!personal) return setCurrent(steps.indexOf('personal'));
    if (!contacts) return;
    const body = toOnboardingBody({ employee, contract, personal, contacts }, withPersonal);
    try {
      const { id: employeeId } = await create.mutateAsync(body);
      toast(t('employees.done.created'));
      letGo();
      router.replace({ pathname: ROUTES.employee, params: { employeeId } });
    } catch (error) {
      if (isStepUpCancelled(error)) return;
      const wrong = steps.filter((step) => forms[step].takeErrors(error));
      const [first] = wrong;
      if (first) setCurrent(steps.indexOf(first));
      else setFormError(apiProblemMessage(error, t));
    }
  };
  const next = async () => {
    setFormError(null);
    const step = steps[current];
    if (current === steps.length - 1) await finish();
    else if (step && (await forms[step].check())) setCurrent(current + 1);
  };
  return {
    steps,
    screen: {
      title: t('employees.new'),
      allowed: can('employees.create') && can('employees.contracts.manage'),
      current,
      onBack: () => setCurrent(current - 1),
      onNext: () => void next(),
      finishLabel: t('employees.onboarding.finish'),
      sending: create.isPending,
      formError,
    },
    employee: useEmployeeFields(forms.employee.form),
    contract: { control: forms.contract.form.control, types: useEmploymentTypeSource() },
    personal: { control: forms.personal.form.control },
    contacts: { control: forms.contacts.form.control },
  };
}
