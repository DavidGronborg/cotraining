// The signed-in user's profile and devices (/v1/me). Every call takes the access token as a bearer;
// lib/auth/session.ts wraps them in withAuth so a 401 refreshes once.
import type { components } from '@cotraining/contracts';

import { ApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type Me = Schemas['MeResponse'];
export type MePatch = Schemas['MePatch'];
export type DeviceRegistration = Schemas['DeviceRegistration'];
export type Device = Schemas['DeviceResponse'];

type Fetch = typeof fetch;

function asMe(body: unknown): Me {
  const b = body as Partial<Me> | undefined;
  if (
    typeof b !== 'object' ||
    b === null ||
    typeof b.id !== 'string' ||
    typeof b.locale !== 'string' ||
    typeof b.timezone !== 'string'
  ) {
    throw new ApiError('shape', '/v1/me answered an unexpected body');
  }
  return {
    id: b.id,
    email: b.email ?? null,
    display_name: b.display_name ?? null,
    locale: b.locale,
    timezone: b.timezone,
    devices: Array.isArray(b.devices) ? b.devices : [],
  };
}

export async function getMe(baseUrl: string, bearer: string, fetchImpl?: Fetch): Promise<Me> {
  return asMe(await requestJson(baseUrl, 'GET', '/v1/me', undefined, { fetchImpl, bearer }));
}

/** Change only the fields given; a 422 (an unknown timezone) leaves the profile as it was. */
export async function updateMe(baseUrl: string, bearer: string, patch: MePatch, fetchImpl?: Fetch): Promise<Me> {
  return asMe(await requestJson(baseUrl, 'PATCH', '/v1/me', patch, { fetchImpl, bearer }));
}

/** This device's push registration: an upsert keyed by the Expo push token; lib/push/store.ts calls it (WP7). */
export async function registerDevice(
  baseUrl: string,
  bearer: string,
  device: DeviceRegistration,
  fetchImpl?: Fetch,
): Promise<Device> {
  return (await requestJson(baseUrl, 'POST', '/v1/me/devices', device, { fetchImpl, bearer })) as Device;
}

export async function removeDevice(baseUrl: string, bearer: string, deviceId: string, fetchImpl?: Fetch): Promise<void> {
  await requestJson(baseUrl, 'DELETE', `/v1/me/devices/${encodeURIComponent(deviceId)}`, undefined, {
    fetchImpl,
    bearer,
  });
}
