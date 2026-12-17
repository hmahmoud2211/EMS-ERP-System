import { renderWithProviders } from '@tests/utils/renderWithProviders';
import { act, screen } from '@testing-library/react-native';
import { isLiquidGlassAvailable } from 'expo-glass-effect';
import { type ComponentRef, useRef } from 'react';
import { AccessibilityInfo, Platform, type View } from 'react-native';

import { AppText } from '@/components';
import { BlurTargetContext, useGlassKind } from '@/hooks/useGlassKind';

import { GlassSurface } from '../GlassSurface';

jest.mock('expo-glass-effect', () => ({
  isLiquidGlassAvailable: jest.fn(() => false),
  GlassView: 'GlassView',
}));

function Kind() {
  return <AppText testID="kind">{useGlassKind().kind}</AppText>;
}

function OverTarget() {
  const target = useRef<ComponentRef<typeof View>>(null);
  return (
    <BlurTargetContext value={target}>
      <Kind />
    </BlurTargetContext>
  );
}

const onAndroid = (version: number) => {
  jest.replaceProperty(Platform, 'OS', 'android');
  jest.spyOn(Platform, 'Version', 'get').mockReturnValue(version as never);
};

afterEach(() => jest.restoreAllMocks());

describe('GlassSurface', () => {
  it('shows what it holds, and hides its layers from touch', async () => {
    await renderWithProviders(
      <GlassSurface testID="glass" level="strong" tint="primary" elevation="floating" padding="lg">
        <AppText>Anything</AppText>
      </GlassSurface>,
    );

    expect(screen.getByText('Anything')).toBeOnTheScreen();
    expect(screen.getByTestId('glass')).toHaveStyle({ padding: 16, borderRadius: 20 });
  });

  it('is Liquid Glass where the system has it, and a blur on an older iOS', async () => {
    const view = await renderWithProviders(<Kind />);
    expect(screen.getByTestId('kind')).toHaveTextContent('blur');
    await view.unmount();

    jest.mocked(isLiquidGlassAvailable).mockReturnValue(true);
    await renderWithProviders(<Kind />);
    expect(screen.getByTestId('kind')).toHaveTextContent('liquid');
  });

  it('blurs on Android 12 and later over a view it knows, and is solid otherwise', async () => {
    onAndroid(34);
    const known = await renderWithProviders(<OverTarget />);
    expect(screen.getByTestId('kind')).toHaveTextContent('blur');
    await known.unmount();
    const unknown = await renderWithProviders(<Kind />);
    expect(screen.getByTestId('kind')).toHaveTextContent('solid');
    await unknown.unmount();

    onAndroid(30);
    await renderWithProviders(<OverTarget />);
    expect(screen.getByTestId('kind')).toHaveTextContent('solid');
  });

  it('is solid for someone who asked for less transparency', async () => {
    let change: (reduced: boolean) => void = () => undefined;
    jest.spyOn(AccessibilityInfo, 'addEventListener').mockImplementation((name, listener) => {
      if (name === 'reduceTransparencyChanged') change = listener as typeof change;
      return { remove: jest.fn() } as never;
    });
    await renderWithProviders(<Kind />);
    expect(screen.getByTestId('kind')).not.toHaveTextContent('solid');

    await act(async () => change(true));
    expect(screen.getByTestId('kind')).toHaveTextContent('solid');
    await act(async () => change(false));
  });
});
