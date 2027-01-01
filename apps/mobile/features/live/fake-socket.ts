// A fake live socket for the tests (W16b, wp4-mobile-live-client), like the server's tests/app/live_support.py
// FakeSocket: it records what the client sends and lets a test play the server (open, a frame, a close). It reaches
// no network. Imported only by tests; it is not named `.test` so that several test files share it.
import type { LiveSocket, SocketFactory } from './client';

export class FakeSocket implements LiveSocket {
  readonly url: string;
  readonly sent: string[] = [];
  /** The code the client closed with, or null while it has not. */
  closedWith: number | null = null;
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  onclose: ((event: { code: number }) => void) | null = null;
  onerror: (() => void) | null = null;

  constructor(url: string) {
    this.url = url;
  }

  send(data: string): void {
    this.sent.push(data);
  }

  close(code?: number): void {
    this.closedWith = code ?? 1005;
  }

  /** The frames sent, parsed. */
  frames(): unknown[] {
    return this.sent.map((s) => JSON.parse(s) as unknown);
  }

  serverOpen(): void {
    this.onopen?.();
  }

  /** A server frame: an object is sent as JSON, a string as it is. */
  serverSend(frame: unknown): void {
    this.onmessage?.({ data: typeof frame === 'string' ? frame : JSON.stringify(frame) });
  }

  serverClose(code: number): void {
    this.onerror?.();
    this.onclose?.({ code });
  }
}

/** A factory that records every socket it made, newest last. */
export function fakeFactory(): { factory: SocketFactory; sockets: FakeSocket[]; last: () => FakeSocket } {
  const sockets: FakeSocket[] = [];
  const factory: SocketFactory = (url) => {
    const socket = new FakeSocket(url);
    sockets.push(socket);
    return socket;
  };
  const last = () => {
    const socket = sockets[sockets.length - 1];
    if (socket === undefined) throw new Error('no socket was made');
    return socket;
  };
  return { factory, sockets, last };
}
