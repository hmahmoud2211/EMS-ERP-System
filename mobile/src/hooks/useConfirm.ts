import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Alert } from 'react-native';

export interface ConfirmOptions {
  /** Translated, as a question: "Sign out?" */
  title: string;
  /** The consequence, translated. */
  message: string;
  /** A verb for the action: "Sign out", never "OK". */
  confirmLabel: string;
  destructive?: boolean;
}

/**
 * The confirmation dialog (DESIGN_SYSTEM §9), as the platform's own alert: it is accessible and
 * familiar on both systems. Resolves true only when the user confirms.
 */
export function useConfirm(): (options: ConfirmOptions) => Promise<boolean> {
  const { t } = useTranslation();
  return useCallback(
    ({ title, message, confirmLabel, destructive = false }: ConfirmOptions) =>
      new Promise<boolean>((resolve) => {
        Alert.alert(
          title,
          message,
          [
            { text: t('actions.cancel'), style: 'cancel', onPress: () => resolve(false) },
            {
              text: confirmLabel,
              style: destructive ? 'destructive' : 'default',
              onPress: () => resolve(true),
            },
          ],
          { cancelable: true, onDismiss: () => resolve(false) },
        );
      }),
    [t],
  );
}
