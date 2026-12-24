import { useState } from 'react';

import { AppButton, AppModal, BarcodeCamera } from '@/components';

export interface ScanButtonProps {
  /** Translated: what is scanned, such as "Scan the barcode". */
  label: string;
  onScanned: (code: string) => void;
}

/** Reads one barcode with the camera, over the screen that asks for it. */
export function ScanButton({ label, onScanned }: ScanButtonProps) {
  const [scanning, setScanning] = useState(false);
  const close = () => setScanning(false);
  return (
    <>
      <AppButton
        label={label}
        icon="barcode-scan"
        onPress={() => setScanning(true)}
        variant="secondary"
      />
      <AppModal visible={scanning} onClose={close} title={label}>
        <BarcodeCamera
          onScanned={(code) => {
            close();
            onScanned(code);
          }}
        />
      </AppModal>
    </>
  );
}
