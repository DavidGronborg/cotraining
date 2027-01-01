// The DualCapture native hard rules, read as text (ADR-0004, AC-4.10, AC-4.11, AC-4.14; W16b, slice
// wp4-dual-capture-module). Native code cannot run in jest, so the rules jest can see are checked in the sources
// themselves: each native file defines the module and its eight functions, opens only in the foreground, closes on
// background and writes to the cache, settles a capture in flight when it closes and checks its session again after
// every asynchronous step (review round 2, F-C1 and F-M1); none has network, photo library, media store, microphone, background or
// foreground-service code; the manifest asks for nothing; the Gradle file pulls no network library; the config
// registers both classes. What the text cannot prove (that it compiles and behaves) is docs/spikes/S-1.md.
import { readFileSync } from 'fs';
import { join } from 'path';

const MODULE = join(__dirname, '..', '..', 'modules', 'dual-capture');

function strip(text: string): string {
  return text
    .replace(/\r\n/g, '\n')
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

const read = (path: string) => strip(readFileSync(join(MODULE, path), 'utf8'));

const SWIFT = read('ios/DualCaptureModule.swift');
const KOTLIN = read('android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt');
const MANIFEST = read('android/src/main/AndroidManifest.xml');
const GRADLE = read('android/build.gradle');
const PODSPEC = readFileSync(join(MODULE, 'ios/DualCapture.podspec'), 'utf8').replace(/\r\n/g, '\n');
const CONFIG = JSON.parse(readFileSync(join(MODULE, 'expo-module.config.json'), 'utf8')) as {
  platforms: string[];
  apple: { modules: string[] };
  android: { modules: string[] };
};

const FUNCTIONS = [
  'capability',
  'open',
  'setPreview',
  'capture',
  'close',
  'discard',
  'permissionStatus',
  'requestPermission',
];

/** The text from `start` up to (not including) `end`, both literal; throws when either is missing. */
function section(text: string, start: string, end: string): string {
  const from = text.indexOf(start);
  const to = text.indexOf(end, from + start.length);
  if (from < 0 || to < 0) throw new Error(`section ${start} .. ${end} not found`);
  return text.slice(from, to);
}

/**
 * Every `call` in `body` must have `guard` between it and the nearest callback entry before it (any of `entries`), so
 * nothing binds, swaps or stores after an asynchronous step without checking the session again. Answers the offsets of
 * the unguarded calls.
 */
function unguarded(body: string, call: string, guard: string, entries: string[]): number[] {
  const bad: number[] = [];
  for (let at = body.indexOf(call); at >= 0; at = body.indexOf(call, at + call.length)) {
    const before = body.slice(0, at);
    const entry = Math.max(...entries.map((e) => before.lastIndexOf(e)));
    if (entry < 0 || !before.slice(entry).includes(guard)) bad.push(at);
  }
  return bad;
}

const KOTLIN_ENTRIES = ['{ f ->', '{ b ->'];

/** The sequential branch's failure entries after the back bind: every `catch (e: Exception)` and every `{ e ->`. */
const FAILURE_ENTRIES = ['catch (e: Exception)', '{ e ->'];
const BACK_BIND = 'bindOne(p, o, CameraSelector.DEFAULT_BACK_CAMERA';

/** Offsets in `seq` of the failure entries after the back bind (RT31). */
function failureExits(seq: string): number[] {
  const from = seq.indexOf(BACK_BIND);
  if (from < 0) return [];
  const found: number[] = [];
  for (const entry of FAILURE_ENTRIES) {
    for (let at = seq.indexOf(entry, from); at >= 0; at = seq.indexOf(entry, at + entry.length)) found.push(at);
  }
  return found.sort((a, b) => a - b);
}

/**
 * Every failure entry after the back bind must run every one of `needles` before its next `job.settle(`, so no exit
 * settles with the front file left behind or the session unbound (RT31). Answers the offsets of the entries that do not.
 */
function exitsMissing(seq: string, needles: string[]): number[] {
  return failureExits(seq).filter((at) => {
    const settle = seq.indexOf('job.settle(', at);
    if (settle < 0) return true;
    const span = seq.slice(at, settle);
    return needles.some((n) => !span.includes(n));
  });
}

const RESTORE_NEEDLES = ['discardFile(f)', 'restoreFront('];

/** Where the sequential branch ends: the front shot's own failure callback (comments are stripped, so code marks it). */
const SEQ_END = '}, { e -> job.settle(Result.failure(e)) })';
const SWIFT_ENTRIES = ['self.queue.async {', 'group.notify(queue: queue) {'];

// Network, photo library or media store, storage outside the cache, microphone, background or foreground service.
const BANNED: RegExp[] = [
  /\bURLSession\b/,
  /\bURLRequest\b/,
  /\bNWConnection\b/,
  /\bHttpURLConnection\b/,
  /okhttp/i,
  /\bSocket\s*\(/,
  /\bPHPhotoLibrary\b/,
  /\bUIImageWriteToSavedPhotosAlbum\b/,
  /\bMediaStore\b/,
  /\bgetExternalFilesDir\b/,
  /\bgetExternalStorage/,
  /\bdocumentDirectory\b/,
  /AVCaptureDeviceInput\s*\(\s*device:\s*audio/,
  /\.audio\b/,
  /\bRECORD_AUDIO\b/,
  /\bstartForeground\b/,
  /\bUIBackgroundModes\b/,
];

const banned = (text: string) => BANNED.filter((re) => re.test(strip(text))).map(String);

describe('DualCapture native sources (as text)', () => {
  it.each([
    ['Swift', SWIFT],
    ['Kotlin', KOTLIN],
  ])('%s defines the module and all eight functions', (_label, text) => {
    expect(text).toContain('Name("DualCapture")');
    for (const name of FUNCTIONS) expect(text).toContain(`AsyncFunction("${name}")`);
  });

  it('Swift opens only while the app is active, closes on resign-active and background, writes to caches', () => {
    expect(SWIFT).toMatch(/applicationState\s*==\s*\.active/);
    expect(SWIFT).toContain('willResignActiveNotification');
    expect(SWIFT).toContain('didEnterBackgroundNotification');
    expect(SWIFT).toContain('OnAppEntersBackground');
    expect(SWIFT).toContain('cachesDirectory');
  });

  it('Kotlin opens only at RESUMED, closes when the activity enters the background, writes to cacheDir', () => {
    expect(KOTLIN).toContain('Lifecycle.State.RESUMED');
    expect(KOTLIN).toContain('OnActivityEntersBackground');
    expect(KOTLIN).toContain('cacheDir');
  });

  it('Kotlin never binds a camera after an asynchronous step without checking the session (F-C1)', () => {
    expect(KOTLIN).toMatch(/private fun alive\(id: Long\): Boolean = openMode != null && sessionId == id/);
    const body = section(KOTLIN, 'private fun capture(', 'private fun shoot(');
    expect(body).toContain('bindOne(');
    expect(unguarded(body, 'bindOne(', 'if (!alive(id))', KOTLIN_ENTRIES)).toEqual([]);
    expect(section(KOTLIN, 'private fun openSession(', 'private fun bindOne(')).toContain('sessionId++');
  });

  it('Kotlin settles the capture in flight and removes its observers when it closes (F-C1, F-M4)', () => {
    const close = section(KOTLIN, 'private fun closeSession()', 'private fun alive(');
    expect(close).toContain('sessionId++');
    const settle = close.indexOf('pending?.settle(');
    expect(settle).toBeGreaterThan(-1);
    // RT41: each index is asserted found before it is compared, so a removed call fails instead of reading -1.
    const closeUnwatch = close.indexOf('unwatchAll()');
    const closeUnbind = close.indexOf('provider?.unbindAll()');
    expect(closeUnwatch).toBeGreaterThan(-1);
    expect(closeUnbind).toBeGreaterThan(-1);
    expect(settle).toBeLessThan(closeUnbind);
    expect(closeUnwatch).toBeLessThan(closeUnbind);
    const bind = section(KOTLIN, 'private fun bindOne(', 'private fun watch(');
    const bindUnwatch = bind.indexOf('unwatchAll()');
    const bindUnbind = bind.indexOf('p.unbindAll()');
    expect(bindUnwatch).toBeGreaterThan(-1);
    expect(bindUnbind).toBeGreaterThan(-1);
    expect(bindUnwatch).toBeLessThan(bindUnbind);
    expect(KOTLIN).toContain('live.removeObserver(observer)');
  });

  it('Kotlin clears a recoverable camera fault when the camera is OPEN again (F-M3)', () => {
    expect(KOTLIN).toMatch(/state\.type == CameraState\.Type\.OPEN && !faultCritical\) sessionFault = null/);
    expect(KOTLIN).toContain('CameraState.ErrorType.CRITICAL');
  });

  it('Swift settles the capture in flight before it drops the photo delegates (F-M1)', () => {
    const close = section(SWIFT, 'private func closeSession()', 'private func alive(');
    expect(close).toContain('sessionId += 1');
    const settle = close.indexOf('pending?.settle(');
    expect(settle).toBeGreaterThan(-1);
    expect(close.indexOf('waiters.removeAll()')).toBeGreaterThan(-1);
    expect(settle).toBeLessThan(close.indexOf('waiters.removeAll()'));
  });

  it('Swift never swaps inputs or stores a photo after an asynchronous step without checking the session', () => {
    expect(SWIFT).toMatch(/private func alive\(_ id: Int\) -> Bool \{\s*return openMode != nil && sessionId == id/);
    const body = section(SWIFT, 'private func captureBoth(', 'private func useInput(');
    for (const call of ['self.useInput(', 'self.store(']) {
      expect(body).toContain(call);
      expect(unguarded(body, call, 'guard self.alive(id)', SWIFT_ENTRIES)).toEqual([]);
    }
  });

  it('Kotlin restores the front camera or holds a fault on every sequential failure after the back bind (RT31, RT35)', () => {
    const helper = section(KOTLIN, 'private fun restoreFront(', 'private fun capture(');
    const guard = helper.indexOf('if (!alive(id)) return');
    const rebind = helper.indexOf('DEFAULT_FRONT_CAMERA');
    expect(guard).toBeGreaterThan(-1);
    expect(rebind).toBeGreaterThan(-1);
    expect(guard).toBeLessThan(rebind);
    expect(helper).toContain('bindOne(');
    expect(helper).toContain('faultCritical = true');

    const body = section(KOTLIN, 'private fun capture(', 'private fun shoot(');
    expect(body).not.toContain('CameraSelector.DEFAULT_FRONT_CAMERA');
    // The sequential branch: from the front saved callback to the front shot's own failure callback.
    const seq = section(body, '{ f ->', SEQ_END);
    expect(seq).toContain(BACK_BIND);
    // The back-bind catch, the nested back-shot catch (RT35) and the back-shot failure callback.
    expect(failureExits(seq).length).toBeGreaterThanOrEqual(3);
    expect(exitsMissing(seq, RESTORE_NEEDLES)).toEqual([]);

    const success = section(seq, '{ b ->', 'Result.success(');
    const closedExit = success.lastIndexOf('closed()))');
    expect(closedExit).toBeGreaterThan(-1);
    expect(success.lastIndexOf('restoreFront(')).toBeGreaterThan(closedExit);
  });

  it('Swift swaps to a named input, never drops the result and checks front before the first shot (RT44)', () => {
    expect(SWIFT).not.toContain('swapInputs');
    expect(SWIFT).not.toContain('@discardableResult');
    expect(SWIFT).toMatch(/private func useInput\(_ session: AVCaptureSession, _ target: AVCaptureDeviceInput\?\) -> Bool/);
    // A call on its own line drops its result.
    expect(SWIFT).not.toMatch(/^\s*(self\.)?useInput\(/m);
    const turn = section(SWIFT, 'private func captureInTurn(', 'private func useInput(');
    const precheck = turn.indexOf('useInput(session, frontInput)');
    const firstShot = turn.indexOf('shoot(output)');
    expect(precheck).toBeGreaterThan(-1);
    expect(firstShot).toBeGreaterThan(-1);
    expect(precheck).toBeLessThan(firstShot);
    expect(turn).toContain('self.useInput(session, self.backInput)');
    expect(turn).toContain('if !self.useInput(session, self.frontInput)');
  });

  it.each([
    ['Swift', SWIFT, 'deletingLastPathComponent()'],
    ['Kotlin', KOTLIN, 'file.parentFile == captureDir().canonicalFile'],
  ])('%s discard deletes only files directly inside its own cache directory (F-M5)', (_label, text, confine) => {
    expect(text).toContain(confine);
  });

  it.each([
    ['Swift', SWIFT],
    ['Kotlin', KOTLIN],
  ])('%s has no network, photo library, media store, microphone or background code', (_label, text) => {
    expect(banned(text)).toEqual([]);
  });

  it('the Android manifest asks for no permission and declares no service', () => {
    expect(MANIFEST).not.toMatch(/uses-permission/);
    expect(MANIFEST).not.toMatch(/<service/);
  });

  it('the Gradle file pulls CameraX at one pinned version and no network library', () => {
    expect(GRADLE).not.toMatch(/okhttp|retrofit|ktor|volley/i);
    expect(GRADLE).toMatch(/def cameraxVersion = '\d+\.\d+\.\d+'/);
    for (const artefact of ['camera-core', 'camera-camera2', 'camera-lifecycle']) {
      expect(GRADLE).toContain(`androidx.camera:${artefact}:\${cameraxVersion}`);
    }
  });

  it('the podspec depends on ExpoModulesCore and AVFoundation only', () => {
    expect(PODSPEC).toContain("s.dependency 'ExpoModulesCore'");
    expect(PODSPEC).toContain("s.frameworks = 'AVFoundation'");
    expect(PODSPEC.match(/s\.dependency/g)).toHaveLength(1);
  });

  it('the module config registers both classes', () => {
    expect(CONFIG.platforms).toEqual(['apple', 'android']);
    expect(CONFIG.apple.modules).toEqual(['DualCaptureModule']);
    expect(CONFIG.android.modules).toEqual(['expo.modules.dualcapture.DualCaptureModule']);
  });
});

describe('the session-guard matcher (self-check)', () => {
  const G = 'if (!alive(id))';

  it('flags a call with no guard after its callback entry', () => {
    expect(unguarded('x { f ->\n  bindOne(p)\n}', 'bindOne(', G, KOTLIN_ENTRIES)).toHaveLength(1);
    expect(unguarded('if (!alive(id)) {}\n x { b ->\n  bindOne(p)\n}', 'bindOne(', G, KOTLIN_ENTRIES)).toHaveLength(1);
  });

  it('passes a call guarded after its callback entry', () => {
    expect(unguarded('x { f ->\n  if (!alive(id)) return\n  bindOne(p)\n}', 'bindOne(', G, KOTLIN_ENTRIES)).toEqual([]);
  });
});

describe('the failure-exit matcher (self-check)', () => {
  const head = 'x { f ->\n  try {\n    bindOne(p, o, CameraSelector.DEFAULT_BACK_CAMERA, back)\n  } ';

  it('flags a catch that settles without restoreFront', () => {
    const seq = head + 'catch (e: Exception) {\n    discardFile(f)\n    job.settle(x)\n  }';
    expect(exitsMissing(seq, RESTORE_NEEDLES)).toHaveLength(1);
  });

  it('flags a failure callback that settles without discardFile', () => {
    const seq =
      head + 'catch (e: Exception) { discardFile(f); restoreFront(p); job.settle(x) }\n shoot(back, { e ->\n restoreFront(p)\n job.settle(y) })';
    expect(failureExits(seq)).toHaveLength(2);
    expect(exitsMissing(seq, RESTORE_NEEDLES)).toHaveLength(1);
  });

  it('passes exits that discard and restore before they settle, and ignores entries before the back bind', () => {
    const seq =
      'catch (e: Exception) { job.settle(z) }\n' +
      head +
      'catch (e: Exception) {\n    discardFile(f)\n    restoreFront(p, o, front, id)\n    job.settle(x)\n  }';
    expect(failureExits(seq)).toHaveLength(1);
    expect(exitsMissing(seq, RESTORE_NEEDLES)).toEqual([]);
  });

  it('flags the Kotlin sequential branch once any one restoreFront call is removed', () => {
    const body = section(KOTLIN, 'private fun capture(', 'private fun shoot(');
    const seq = section(body, '{ f ->', SEQ_END);
    const call = 'restoreFront(p, o, front, id)';
    const failures = failureExits(seq);
    let checked = 0;
    for (let at = seq.indexOf(call); at >= 0; at = seq.indexOf(call, at + call.length)) {
      const cut = seq.slice(0, at) + seq.slice(at + call.length);
      // A call inside a failure exit makes that exit flagged; the success path's call is pinned by the RT31 test.
      const inFailure = failures.some((entry) => entry < at && seq.indexOf('job.settle(', entry) > at);
      if (inFailure) {
        expect(exitsMissing(cut, RESTORE_NEEDLES)).toHaveLength(1);
        checked += 1;
      }
    }
    expect(checked).toBe(3);
  });
});

describe('the banned-token matcher (self-check)', () => {
  it.each([
    'let task = URLSession.shared.dataTask(with: url)',
    'PHPhotoLibrary.shared().performChanges {}',
    'val uri = MediaStore.Images.Media.EXTERNAL_CONTENT_URI',
    'val mic = Manifest.permission.RECORD_AUDIO',
    'startForeground(1, notification)',
    'let input = try AVCaptureDeviceInput(device: audio)',
    'let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)',
  ])('flags %s', (line) => {
    expect(banned(line)).not.toEqual([]);
  });

  it.each([
    '// no URLSession here',
    '/* no MediaStore */',
    'let dir = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)',
    'val dir = File(context.cacheDir, "DualCapture")',
  ])('passes %s', (line) => {
    expect(banned(line)).toEqual([]);
  });
});
