import { makeNonce, sha256Hex } from './nonce';

// expo-crypto is native; the mock computes the same values with Node's crypto.
jest.mock('expo-crypto', () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const nodeCrypto = require('crypto') as typeof import('crypto');
  return {
    CryptoDigestAlgorithm: { SHA256: 'SHA-256' },
    CryptoEncoding: { HEX: 'hex' },
    getRandomBytes: (n: number) => new Uint8Array(nodeCrypto.randomBytes(n)),
    digestStringAsync: async (algorithm: string, data: string) => {
      if (algorithm !== 'SHA-256') throw new Error(`unexpected algorithm ${algorithm}`);
      return nodeCrypto.createHash('sha256').update(data, 'utf8').digest('hex');
    },
  };
});

describe('nonce', () => {
  it('hashes with SHA-256 hex (the known vector for "abc")', async () => {
    await expect(sha256Hex('abc')).resolves.toBe(
      'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
    );
  });

  it('makes a 32-byte raw nonce in hex and its hash', async () => {
    const n = await makeNonce();
    expect(n.raw).toMatch(/^[0-9a-f]{64}$/);
    expect(n.sha256Hex).toBe(await sha256Hex(n.raw));
  });

  it('makes a different nonce every time', async () => {
    const [a, b] = await Promise.all([makeNonce(), makeNonce()]);
    expect(a.raw).not.toBe(b.raw);
  });
});
