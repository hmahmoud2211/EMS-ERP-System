import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails } from '@/localization';

import {
  evaluationsApi,
  type SupplierEvaluationRead,
  type SupplierRead,
} from '../api/suppliersApi';
import { SCORE_PARTS } from '../constants/procurement';
import { suppliers, useEvaluationsQuery } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** How a supplier did, each time it was looked at. An evaluation doesn't change: one entered by
 * mistake is deleted. */
export function useSupplierEvaluations(supplier: SupplierRead) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { id: supplierId, can_manage: changes } = supplier;
  const action = useRecordAction(
    (evaluationId: string) => evaluationsApi(supplierId).remove(evaluationId),
    [suppliers.keys.all],
  );
  const remove = (evaluation: SupplierEvaluationRead, date: string) =>
    void action.run({
      send: evaluation.id,
      confirm: {
        title: t('procurement.evaluations.deleteTitle', { date }),
        message: t('procurement.evaluations.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
  return {
    query: useEvaluationsQuery(supplierId),
    row: (evaluation: SupplierEvaluationRead) => {
      const date = text.day(evaluation.evaluated_on) ?? '';
      return {
        title: joinDetails(
          SCORE_PARTS.map((part) =>
            t('procurement.evaluations.part', {
              name: t(`procurement.evaluations.${part}`),
              score: text.number(evaluation[part]),
            }),
          ),
        ),
        subtitle: joinDetails([date, evaluation.created_by?.display_name]),
        meta: evaluation.comment ?? undefined,
        remove: changes
          ? {
              label: t('procurement.evaluations.delete', { date }),
              onPress: () => remove(evaluation, date),
            }
          : null,
      };
    },
    add: changes && {
      label: t('procurement.evaluations.new'),
      onPress: () =>
        router.push({ pathname: ROUTES.newSupplierEvaluation, params: { supplierId } }),
    },
  };
}
