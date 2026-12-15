import { apiClient, type Schema } from '@/api';

export type TimeZoneList = Schema<'TimeZoneList'>;

/** The choices behind the preferences (D-083). Used only through this feature's query hooks. */
export const preferencesApi = {
  async timeZones(signal?: AbortSignal): Promise<TimeZoneList> {
    const { data } = await apiClient.get<TimeZoneList>('/time-zones', { signal });
    return data;
  },
};
