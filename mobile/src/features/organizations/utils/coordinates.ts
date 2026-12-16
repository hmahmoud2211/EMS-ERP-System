import { normalDecimal } from '@/components';

export interface Coordinates {
  latitude: string;
  longitude: string;
}

const PAIR = /^(-?\d{1,3}(?:\.\d+)?)\s*[,،;\s]\s*(-?\d{1,3}(?:\.\d+)?)$/;
// About ten centimetres: the API keeps no more.
const DECIMALS = 6;
const MOST = { latitude: 90, longitude: 180 };

/**
 * A place on the map as a map app copies it, such as "30.044420, 31.235712"; null for anything
 * else, or for a place that isn't on the earth.
 */
export function readCoordinates(text: string): Coordinates | null {
  const [, latitude = '', longitude = ''] = PAIR.exec(normalDecimal(text)) ?? [];
  if (latitude === '' || longitude === '') return null;
  const [north, east] = [Number(latitude), Number(longitude)];
  if (Math.abs(north) > MOST.latitude || Math.abs(east) > MOST.longitude) return null;
  return { latitude: north.toFixed(DECIMALS), longitude: east.toFixed(DECIMALS) };
}
