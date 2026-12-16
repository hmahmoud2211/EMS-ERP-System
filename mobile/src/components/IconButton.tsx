import { Pressable } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';

export interface IconButtonProps {
  icon: AppIconName;
  /** Translated: what it does, as nothing else says it. */
  label: string;
  onPress: () => void;
  disabled?: boolean;
}

/** A button that is only an icon, where the icon is a familiar one, such as an arrow. */
export function IconButton({ icon, label, onPress, disabled = false }: IconButtonProps) {
  const styles = useStyles();
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
      disabled={disabled}
      style={({ pressed }) => [
        styles.button,
        pressed && styles.pressed,
        disabled && styles.disabled,
      ]}
    >
      <AppIcon name={icon} size="lg" />
    </Pressable>
  );
}

const useStyles = createStyles(({ radius, layout }) => ({
  button: {
    width: layout.minTouchTarget,
    height: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.pill,
  },
  pressed: { opacity: layout.opacity.pressed },
  disabled: { opacity: layout.opacity.disabled },
}));
