import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiProblemMessage } from '@/api';
import { type ActionItem, type SheetChoice, useToast } from '@/components';
import { useOpenFile } from '@/hooks/useOpenFile';

import { type PdfLanguage, quotationsApi } from '../api/salesApi';

export interface PrintedRevision {
  quotationId: string;
  revisionNo: number;
  /** Approved once: its PDF is kept, and the same one comes back each time (D-127). */
  approved: boolean;
}

/** A revision as a PDF in the customer's language, opened in the system's viewer. Before its
 * approval it is a draft to check, marked as one. */
export function useQuotationPdf(revision: PrintedRevision | null) {
  const { t } = useTranslation();
  const toast = useToast();
  const files = useOpenFile();
  const [choosing, setChoosing] = useState(false);
  const making = useMutation({
    mutationFn: (language: PdfLanguage) =>
      quotationsApi.pdf(revision?.quotationId ?? '', revision?.revisionNo ?? 0, language),
    onSuccess: files.open,
    onError: (error) => toast(apiProblemMessage(error, t)),
  });
  const busy = making.isPending || files.openingId !== null;
  const choices: SheetChoice<PdfLanguage>[] = [
    { key: 'en', title: t('language.names.en') },
    { key: 'ar', title: t('language.names.ar') },
  ];
  const item: ActionItem | null = revision && {
    key: 'pdf',
    label: t(revision.approved ? 'sales.pdf.open' : 'sales.pdf.draft'),
    icon: 'file-pdf-box',
    onPress: () => (busy ? toast(t('sales.pdf.making')) : setChoosing(true)),
  };
  return {
    item,
    languages: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('sales.pdf.language'),
      message: revision?.approved ? undefined : t('sales.pdf.draftMessage'),
      choices,
      onChoose: (language: PdfLanguage) => {
        setChoosing(false);
        toast(t('sales.pdf.making'));
        making.mutate(language);
      },
    },
  };
}
