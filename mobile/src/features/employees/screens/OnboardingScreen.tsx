import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { AppText, StepsScreen } from '@/components';

import { ContractFields } from '../components/ContractFields';
import { EmergencyContactRows } from '../components/EmergencyContactRows';
import { EmployeeFields } from '../components/EmployeeFields';
import { PersonalDetailsFields } from '../components/PersonalDetailsFields';
import type { OnboardingStep } from '../hooks/useOnboardingForms';
import { useOnboardingScreen } from '../hooks/useOnboardingScreen';

/** A new employee in steps, with their first contract: `/employees/onboarding`. */
export function OnboardingScreen() {
  const { t } = useTranslation();
  const { screen, steps, employee, contract, personal, contacts } = useOnboardingScreen();
  const contents: Record<OnboardingStep, ReactNode> = {
    employee: <EmployeeFields {...employee} />,
    contract: <ContractFields {...contract} first />,
    personal: (
      <>
        <AppText tone="secondary">{t('employees.onboarding.personalIntro')}</AppText>
        <PersonalDetailsFields {...personal} />
      </>
    ),
    contacts: <EmergencyContactRows {...contacts} />,
  };
  return (
    <StepsScreen
      {...screen}
      steps={steps.map((step) => ({
        key: step,
        title: t(`employees.onboarding.${step}`),
        content: contents[step],
      }))}
    />
  );
}
