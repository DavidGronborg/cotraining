// The sign-in nonce (services/api/AGENTS.md "Nonce contract", F-m24): a random raw nonce.
// Apple gets one per attempt, Google one per mounted sign-in hook (W4 decision 6).
// Apple receives its SHA-256 hex and puts that in the ID token; Google receives the raw nonce. The API
// always receives the raw nonce with the ID token and checks it.
import * as Crypto from 'expo-crypto';

export type Nonce = { raw: string; sha256Hex: string };

function hex(bytes: Uint8Array): string {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

export function sha256Hex(raw: string): Promise<string> {
  return Crypto.digestStringAsync(Crypto.CryptoDigestAlgorithm.SHA256, raw, {
    encoding: Crypto.CryptoEncoding.HEX,
  });
}

/** A random raw nonce: 32 bytes as hex. */
export function rawNonce(): string {
  return hex(Crypto.getRandomBytes(32));
}

export async function makeNonce(): Promise<Nonce> {
  const raw = rawNonce();
  return { raw, sha256Hex: await sha256Hex(raw) };
}
