import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppTextInput, type AppTextInputProps } from './AppTextInput';
import { IconButton } from './IconButton';

export interface SecretTextInputProps extends AppTextInputProps {
  /** The field's translated label, for the button that shows what was typed. */
  label: string;
}

/** A field for a password, dotted out until whoever types it asks to see it. `FormTextField` uses
 * it for `secureTextEntry`. */
export function SecretTextInput({ label, style, ...props }: SecretTextInputProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const [shown, setShown] = useState(false);
  return (
    <View>
      <AppTextInput {...props} secureTextEntry={!shown} style={[styles.input, style]} />
      <View style={styles.toggle}>
        <IconButton
          icon={shown ? 'eye-off-outline' : 'eye-outline'}
          label={t(shown ? 'forms.hideTyped' : 'forms.showTyped', { label })}
          onPress={() => setShown(!shown)}
        />
      </View>
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  // Room for the button, whichever side the text starts at.
  input: { paddingEnd: layout.minTouchTarget + spacing.sm },
  toggle: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    end: spacing.xs,
    justifyContent: 'center',
  },
}));
