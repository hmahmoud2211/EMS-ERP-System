import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { Stay } from '../api/attendanceApi';
import { arrivedLate } from '../utils/stays';

export interface StayCardProps {
  stay: Stay;
  /** Translated, when a day has several. */
  title?: string;
}

/** From a check-in to its check-out: when, how it was recorded, and where. Never a position:
 * only whether it was inside one of the organization's places. */
export function StayCard({ stay, title }: StayCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const place = stay.business_location;
  const recorded = (
    at: string,
    receivedAt: string | null,
    method: Stay['check_out_method'],
    found: Stay['check_in_place'],
    meters: number | null,
  ) =>
    joinDetails([
      format.dateTime(at),
      method === 'manual' && t('attendance.stays.entered'),
      method === 'mobile' &&
        arrivedLate(at, receivedAt) &&
        receivedAt !== null &&
        t('attendance.stays.arrived', { time: format.dateTime(receivedAt) }),
      found &&
        (found === 'outside' && meters !== null
          ? t('attendance.places.outsideBy', { meters: format.number(meters) })
          : t(`attendance.places.${found}`)),
    ]);
  return (
    <AppCard title={title}>
      <DetailRow
        label={t('attendance.fields.checkIn')}
        value={recorded(
          stay.check_in_at,
          stay.check_in_received_at,
          stay.check_in_method,
          stay.check_in_place,
          stay.check_in_distance_meters,
        )}
      />
      <DetailRow
        label={t('attendance.fields.checkOut')}
        value={
          stay.check_out_at
            ? recorded(
                stay.check_out_at,
                stay.check_out_received_at,
                stay.check_out_method,
                stay.check_out_place,
                stay.check_out_distance_meters,
              )
            : t('attendance.noCheckOut')
        }
      />
      <DetailRow
        label={t('attendance.fields.where')}
        value={joinDetails([
          t(`attendance.modes.${stay.work_mode}`),
          place && name(place.name_en, place.name_ar),
        ])}
      />
    </AppCard>
  );
}
