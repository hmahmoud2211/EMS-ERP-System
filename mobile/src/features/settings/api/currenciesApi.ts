import { apiClient, type Schema } from '@/api';

export type CurrencyRead = Schema<'CurrencyRead'>;

/** The currencies every organization of the deployment may use (D-095). */
export const currenciesApi = {
  async list(signal?: AbortSignal): Promise<CurrencyRead[]> {
    const { data } = await apiClient.get<Schema<'CurrencyList'>>('/currencies', { signal });
    return data.items;
  },
  async activate(code: string, active: boolean): Promise<CurrencyRead> {
    const action = active ? 'activate' : 'deactivate';
    const { data } = await apiClient.post<CurrencyRead>(`/currencies/${code}/actions/${action}`);
    return data;
  },
};
