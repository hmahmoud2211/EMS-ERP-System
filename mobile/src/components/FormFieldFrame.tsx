import type { ReactNode } from 'react';

import { AppText } from './AppText';
import { FormErrorMessage } from './FormErrorMessage';
import { FormFieldAnchor, type FormFieldAnchorProps } from './FormFieldAnchor';

export interface FormFieldFrameProps extends Omit<FormFieldAnchorProps, 'children'> {
  /** Translated. The control inside reads it out, so screen readers skip it here. */
  label: string;
  required?: boolean;
  /** Translated; replaces the helper while the field is invalid. */
  error?: string;
  helper?: string;
  children: ReactNode;
}

/**
 * A form control's frame (DESIGN_SYSTEM §9): the label above it, the error or helper below. Give
 * it `field.ref`, so the field comes into view when it is the first one wrong.
 */
export function FormFieldFrame({
  label,
  required = false,
  error,
  helper,
  children,
  ...anchor
}: FormFieldFrameProps) {
  return (
    <FormFieldAnchor {...anchor}>
      <AppText
        variant="label"
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
      >
        {required ? `${label} *` : label}
      </AppText>
      {children}
      {error ? (
        <FormErrorMessage message={error} />
      ) : (
        helper && (
          <AppText variant="caption" tone="secondary">
            {helper}
          </AppText>
        )
      )}
    </FormFieldAnchor>
  );
}
