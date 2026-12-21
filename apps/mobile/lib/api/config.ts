// The API base URL, from the app config (app.config.ts `extra.apiBaseUrl`, which reads
// EXPO_PUBLIC_API_BASE_URL). Components never hold a URL; a missing value is an error, not a default.
import Constants from 'expo-constants';

export class ConfigurationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ConfigurationError';
  }
}

export function apiBaseUrl(): string {
  const value: unknown = Constants.expoConfig?.extra?.apiBaseUrl;
  if (typeof value !== 'string' || value.length === 0) {
    throw new ConfigurationError('extra.apiBaseUrl is missing from the app config (app.config.ts)');
  }
  return value;
}
