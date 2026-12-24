import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, BarcodeCamera, ScreenContainer } from '@/components';

import { ScanResult } from '../components/ScanResult';
import { TypedBarcode } from '../components/TypedBarcode';
import { useScanProductScreen } from '../hooks/useScanProductScreen';

/** Finds a product by its barcode: read by the camera, or typed. */
export function ScanProductScreen() {
  const { t } = useTranslation();
  const screen = useScanProductScreen();
  const title = t('inventory.scan.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll title={title}>
      {screen.looking ? (
        <ScanResult
          query={screen.looking}
          missing={screen.missing}
          add={screen.add}
          onAgain={screen.again}
        />
      ) : (
        <>
          {screen.camera && <BarcodeCamera onScanned={screen.find} />}
          <TypedBarcode onFind={screen.find} />
        </>
      )}
    </ScreenContainer>
  );
}
