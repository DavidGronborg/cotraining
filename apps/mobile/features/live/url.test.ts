// The live channel's address comes from the API base URL and carries nothing else: no token, no query.
import { liveUrl } from './url';

describe('liveUrl', () => {
  it.each([
    ['http://localhost:4710', 'ws://localhost:4710/v1/live'],
    ['http://localhost:4710/', 'ws://localhost:4710/v1/live'],
    ['https://api.synthetic.test', 'wss://api.synthetic.test/v1/live'],
    ['https://api.synthetic.test//', 'wss://api.synthetic.test/v1/live'],
    ['HTTPS://api.synthetic.test', 'wss://api.synthetic.test/v1/live'],
  ])('maps %s to %s', (base, url) => {
    expect(liveUrl(base)).toBe(url);
  });

  it.each(['ftp://api.synthetic.test', 'api.synthetic.test', '', 'https://api.synthetic.test/?token=x', 'ws://api.synthetic.test'])(
    'refuses %j',
    (base) => {
      expect(() => liveUrl(base)).toThrow();
    },
  );
});
