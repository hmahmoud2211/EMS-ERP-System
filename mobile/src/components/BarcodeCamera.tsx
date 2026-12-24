import { type BarcodeType, CameraView } from 'expo-camera';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useBarcodeCamera } from '@/hooks/useBarcodeCamera';
import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconButton } from './IconButton';
import { LoadingState } from './states/LoadingState';
import { StateMessage } from './states/StateMessage';

export interface BarcodeCameraProps {
  /** What was read, as the API keeps a product's barcode. Show something else once it has come:
   * the camera goes on reading for as long as it is shown. */
  onScanned: (code: string) => void;
}

/** What is printed on products, spare parts, and their cartons. */
const BARCODES: { barcodeTypes: BarcodeType[] } = {
  barcodeTypes: [
    ...(['ean13', 'ean8', 'upc_a', 'upc_e', 'itf14'] as const),
    ...(['code128', 'code39', 'code93', 'qr', 'datamatrix'] as const),
  ],
};

/**
 * The camera that reads barcodes and QR codes, with its light. It asks for the camera as it opens,
 * and says what to do when it was refused or doesn't work. No picture is taken or kept.
 */
export function BarcodeCamera({ onScanned }: BarcodeCameraProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const camera = useBarcodeCamera(onScanned);
  const { status, torch } = camera;
  if (status === 'checking') return <LoadingState />;
  if (status !== 'ready') {
    const refused = { title: t('scanner.refusedTitle'), message: t('scanner.refusedMessage') };
    const states = {
      ask: { ...refused, action: { label: t('scanner.allow'), onPress: camera.allow } },
      blocked: {
        ...refused,
        action: { label: t('scanner.settings'), onPress: camera.openSettings },
      },
      broken: { title: t('scanner.brokenTitle'), message: t('scanner.brokenMessage') },
    };
    return <StateMessage icon="camera-outline" {...states[status]} />;
  }
  return (
    <View style={styles.group}>
      <View style={styles.frame}>
        <CameraView
          style={styles.camera}
          facing="back"
          enableTorch={torch}
          barcodeScannerSettings={BARCODES}
          onBarcodeScanned={({ data }) => camera.read(data)}
          onMountError={camera.onBroken}
          accessibilityLabel={t('scanner.hint')}
        />
        <View style={styles.torch}>
          <IconButton
            icon={torch ? 'flashlight-off' : 'flashlight'}
            label={t(torch ? 'scanner.torchOff' : 'scanner.torchOn')}
            onPress={camera.toggleTorch}
            variant="surface"
          />
        </View>
      </View>
      <AppText
        tone={camera.unreadable ? 'danger' : 'secondary'}
        align="center"
        accessibilityLiveRegion="polite"
      >
        {t(camera.unreadable ? 'scanner.unreadable' : 'scanner.hint')}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  group: { gap: spacing.md },
  frame: {
    width: '100%',
    maxWidth: layout.maxFormWidth,
    alignSelf: 'center',
    aspectRatio: 1,
    overflow: 'hidden',
    borderRadius: radius.xl,
    backgroundColor: colors.surfaceMuted,
  },
  camera: { flex: 1 },
  torch: { position: 'absolute', bottom: spacing.md, end: spacing.md },
}));
