// DualCapture on iOS (ADR-0004; W16b, slice wp4-dual-capture-module). Thin on purpose: it opens the cameras, takes a
// front and back pair, reports facts (mode, measured gap, failure codes) and closes. Every rule about what a pair may
// be (the gap limit, the error mapping, one capture at a time) lives in features/capture/, where jest can test it.
//
// Hard rules (ADR-0004, AC-4.10, AC-4.11): opens only while the app is active; closes at once on resign-active and
// background; writes only to the app cache directory; no network, no photo library, no microphone; never touches the
// OS camera indicator. Nothing here was compiled by an agent: the first build is David's (docs/spikes/S-1.md V11).
//
// Session identity (review round 2, F-M1): every open and every close starts a new `sessionId`. `closeSession` settles
// the capture in flight with `not_open` before it drops the photo delegates, so its promise always settles; a capture
// checks `alive(id)` after every asynchronous step and never swaps inputs or stores a photo for a closed session. A
// photo stored before a later step fails is deleted again, so no file is left that nobody owns (F-M5).
//
// Sequential labelling (review round 3, RT44): the sequential path swaps to a named input through `useInput`, whose
// result is never dropped, and refuses a capture `busy` when the front input cannot be restored before its first shot.
// Sequential `gapMs` runs from the first photo callback to the second, so it includes the swap and the second
// processing (RT49). `capability()` is an upper bound: `openSession` may settle on sequential when the multi-cam
// hardware or pressure cost is over budget, and the pair's `mode` is what a capture records (RT48).
import AVFoundation
import ExpoModulesCore
import UIKit

final class DualCaptureException: Exception {}

private func fault(_ code: String, _ reason: String) -> DualCaptureException {
  return DualCaptureException(name: "DualCaptureException", description: reason, code: code)
}

private final class PhotoWaiter: NSObject, AVCapturePhotoCaptureDelegate {
  private let done: (Result<Data, DualCaptureException>) -> Void

  init(done: @escaping (Result<Data, DualCaptureException>) -> Void) {
    self.done = done
  }

  func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
    if let error = error {
      done(.failure(fault("capture_failed", error.localizedDescription)))
      return
    }
    guard let data = photo.fileDataRepresentation() else {
      done(.failure(fault("capture_failed", "The photo had no data")))
      return
    }
    done(.success(data))
  }
}

// The capture in flight: settled once, by its own callbacks or by closeSession. Lives on `queue` only.
private final class Pending {
  let id: Int
  private let promise: Promise
  private(set) var settled = false

  init(id: Int, promise: Promise) {
    self.id = id
    self.promise = promise
  }

  func settle(_ result: Result<[String: Any], DualCaptureException>) {
    guard !settled else { return }
    settled = true
    switch result {
    case .success(let pair): promise.resolve(pair)
    case .failure(let e): promise.reject(e)
    }
  }
}

public class DualCaptureModule: Module {
  private let queue = DispatchQueue(label: "dk.dsgit.cotraining.dualcapture")
  private var session: AVCaptureSession?
  private var frontOutput: AVCapturePhotoOutput?
  private var backOutput: AVCapturePhotoOutput?
  private var frontInput: AVCaptureDeviceInput?
  private var backInput: AVCaptureDeviceInput?
  private var openMode: String?
  private var previewOn = false
  private var sessionId = 0
  private var sessionFault: String?
  private var pending: Pending?
  private var waiters: [PhotoWaiter] = []
  private var observers: [NSObjectProtocol] = []

  public func definition() -> ModuleDefinition {
    Name("DualCapture")

    OnCreate {
      self.observeApp()
    }

    OnDestroy {
      self.removeObservers()
      self.queue.sync { self.closeSession() }
    }

    OnAppEntersBackground {
      self.queue.async { self.closeSession() }
    }

    AsyncFunction("capability") { () -> String in
      return self.capability()
    }

    AsyncFunction("permissionStatus") { () -> String in
      return self.permissionState(AVCaptureDevice.authorizationStatus(for: .video))
    }

    AsyncFunction("requestPermission") { (promise: Promise) in
      AVCaptureDevice.requestAccess(for: .video) { _ in
        promise.resolve(self.permissionState(AVCaptureDevice.authorizationStatus(for: .video)))
      }
    }

    AsyncFunction("open") { (options: [String: Any], promise: Promise) in
      guard UIApplication.shared.applicationState == .active else {
        promise.reject(fault("not_active", "The app is not active"))
        return
      }
      guard AVCaptureDevice.authorizationStatus(for: .video) == .authorized else {
        promise.reject(fault("permission_denied", "Camera permission is not granted"))
        return
      }
      let preview = (options["preview"] as? Bool) ?? false
      self.queue.async {
        do {
          try self.openSession(preview: preview)
          promise.resolve(nil)
        } catch let e as DualCaptureException {
          self.closeSession()
          promise.reject(e)
        } catch {
          self.closeSession()
          promise.reject(fault("capture_failed", error.localizedDescription))
        }
      }
    }.runOnQueue(.main)

    AsyncFunction("setPreview") { (on: Bool, promise: Promise) in
      self.queue.async {
        guard self.session != nil else {
          promise.reject(fault("not_open", "The cameras are not open"))
          return
        }
        // D-c: no preview view exists in this slice; the flag is kept for the view a capture slice adds.
        self.previewOn = on
        promise.resolve(nil)
      }
    }

    AsyncFunction("capture") { (promise: Promise) in
      self.queue.async { self.capture(promise) }
    }

    // Deletes photos this module wrote that the wrapper rejected (gap_exceeded, a malformed pair). Only files directly
    // inside Caches/DualCapture/ are touched; any other URI is ignored.
    AsyncFunction("discard") { (uris: [String], promise: Promise) in
      self.queue.async {
        for uri in uris { self.discardFile(uri) }
        promise.resolve(nil)
      }
    }

    AsyncFunction("close") { (promise: Promise) in
      self.queue.async {
        self.closeSession()
        promise.resolve(nil)
      }
    }
  }

  // MARK: - Facts

  private func camera(_ position: AVCaptureDevice.Position) -> AVCaptureDevice? {
    return AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: position)
  }

  private func capability() -> String {
    guard camera(.front) != nil, camera(.back) != nil else { return "none" }
    return AVCaptureMultiCamSession.isMultiCamSupported ? "simultaneous" : "sequential"
  }

  private func permissionState(_ status: AVAuthorizationStatus) -> String {
    switch status {
    case .authorized: return "granted"
    case .notDetermined: return "undetermined"
    default: return "blocked"
    }
  }

  // MARK: - Session (always on `queue`)

  private func openSession(preview: Bool) throws {
    if session != nil { return }
    guard let front = camera(.front), let back = camera(.back) else {
      throw fault("unsupported", "This device has no front and back camera")
    }
    sessionId += 1
    sessionFault = nil
    previewOn = preview
    if AVCaptureMultiCamSession.isMultiCamSupported, try openMultiCam(front: front, back: back) {
      openMode = "simultaneous"
    } else {
      try openSequential(front: front, back: back)
      openMode = "sequential"
    }
    observeSession()
    session?.startRunning()
  }

  // A device input that cannot be made means the camera is held elsewhere or restricted: `busy` (F-m1).
  private func deviceInput(_ device: AVCaptureDevice) throws -> AVCaptureDeviceInput {
    do {
      return try AVCaptureDeviceInput(device: device)
    } catch {
      throw fault("busy", error.localizedDescription)
    }
  }

  // Both cameras at once. Answers false (and leaves nothing open) when the pair would exceed the hardware budget.
  // Every exit commits the configuration it began (F-m6).
  private func openMultiCam(front: AVCaptureDevice, back: AVCaptureDevice) throws -> Bool {
    let multi = AVCaptureMultiCamSession()
    multi.beginConfiguration()
    var pairs: [(AVCaptureDeviceInput, AVCapturePhotoOutput)] = []
    do {
      for device in [front, back] {
        let input = try deviceInput(device)
        let output = AVCapturePhotoOutput()
        guard multi.canAddInput(input), multi.canAddOutput(output) else {
          multi.commitConfiguration()
          return false
        }
        multi.addInputWithNoConnections(input)
        multi.addOutputWithNoConnections(output)
        let ports = input.ports(for: .video, sourceDeviceType: device.deviceType, sourceDevicePosition: device.position)
        let connection = AVCaptureConnection(inputPorts: ports, output: output)
        guard multi.canAddConnection(connection) else {
          multi.commitConfiguration()
          return false
        }
        multi.addConnection(connection)
        pairs.append((input, output))
      }
    } catch {
      multi.commitConfiguration()
      throw error
    }
    multi.commitConfiguration()
    if multi.hardwareCost > 1.0 || multi.systemPressureCost > 1.0 {
      return false
    }
    session = multi
    frontInput = pairs[0].0
    frontOutput = pairs[0].1
    backInput = pairs[1].0
    backOutput = pairs[1].1
    return true
  }

  // One camera at a time: the front input first, swapped for the back one inside `capture`.
  private func openSequential(front: AVCaptureDevice, back: AVCaptureDevice) throws {
    let frontIn = try deviceInput(front)
    let backIn = try deviceInput(back)
    let single = AVCaptureSession()
    single.beginConfiguration()
    single.sessionPreset = .photo
    let output = AVCapturePhotoOutput()
    guard single.canAddInput(frontIn), single.canAddOutput(output) else {
      single.commitConfiguration()
      throw fault("busy", "The camera could not be configured")
    }
    single.addInput(frontIn)
    single.addOutput(output)
    single.commitConfiguration()
    session = single
    frontInput = frontIn
    backInput = backIn
    frontOutput = output
    backOutput = output
  }

  // Settles the capture in flight with `not_open` first, then drops the delegates and stops the session, and starts a
  // new session id so a late photo callback of the old session does nothing.
  private func closeSession() {
    sessionId += 1
    pending?.settle(.failure(fault("not_open", "The cameras were closed during the capture")))
    pending = nil
    if let session = session {
      session.stopRunning()
      for input in session.inputs { session.removeInput(input) }
      for output in session.outputs { session.removeOutput(output) }
    }
    removeSessionObservers()
    session = nil
    frontInput = nil
    backInput = nil
    frontOutput = nil
    backOutput = nil
    openMode = nil
    sessionFault = nil
    waiters.removeAll()
  }

  private func alive(_ id: Int) -> Bool {
    return openMode != nil && sessionId == id
  }

  // MARK: - Capture (on `queue`)

  private func capture(_ promise: Promise) {
    guard let session = session, let mode = openMode, let frontOut = frontOutput, let backOut = backOutput else {
      promise.reject(fault("not_open", "The cameras are not open"))
      return
    }
    if let code = sessionFault {
      promise.reject(fault(code, "The camera session was interrupted"))
      return
    }
    guard pending == nil else {
      promise.reject(fault("busy", "A capture is already running"))
      return
    }
    if underPressure() {
      promise.reject(fault("thermal", "The device is too hot to capture"))
      return
    }
    let job = Pending(id: sessionId, promise: promise)
    pending = job
    // Runs on `queue`. Only the capture's own session clears `pending` and the delegates; a close already did both.
    let finish: (Result<[String: Any], DualCaptureException>) -> Void = { result in
      if self.pending === job {
        self.pending = nil
        self.waiters.removeAll()
      }
      job.settle(result)
    }
    if mode == "simultaneous" {
      captureBoth(id: job.id, front: frontOut, back: backOut, finish: finish)
    } else {
      captureInTurn(id: job.id, session: session, output: frontOut, finish: finish)
    }
  }

  private func closedDuringCapture() -> DualCaptureException {
    return fault("not_open", "The cameras were closed during the capture")
  }

  private func captureBoth(
    id: Int,
    front: AVCapturePhotoOutput,
    back: AVCapturePhotoOutput,
    finish: @escaping (Result<[String: Any], DualCaptureException>) -> Void
  ) {
    let group = DispatchGroup()
    var frontResult: Result<Data, DualCaptureException>?
    var backResult: Result<Data, DualCaptureException>?
    group.enter()
    group.enter()
    shoot(front) { r in self.queue.async { frontResult = r; group.leave() } }
    shoot(back) { r in self.queue.async { backResult = r; group.leave() } }
    group.notify(queue: queue) {
      guard self.alive(id) else {
        finish(.failure(self.closedDuringCapture()))
        return
      }
      var stored: [String] = []
      do {
        let f = try self.store(frontResult?.get(), side: "front")
        stored.append(f)
        let b = try self.store(backResult?.get(), side: "back")
        stored.append(b)
        finish(.success(["front": f, "back": b, "mode": "simultaneous", "gapMs": 0]))
      } catch let e as DualCaptureException {
        for uri in stored { self.discardFile(uri) }
        finish(.failure(e))
      } catch {
        for uri in stored { self.discardFile(uri) }
        finish(.failure(fault("capture_failed", error.localizedDescription)))
      }
    }
  }

  private func captureInTurn(
    id: Int,
    session: AVCaptureSession,
    output: AVCapturePhotoOutput,
    finish: @escaping (Result<[String: Any], DualCaptureException>) -> Void
  ) {
    // RT44: a session whose previous swap back was refused still has the back input in; shooting now would label the
    // back camera `front`. Refuse busy until the front input is in again.
    guard useInput(session, frontInput) else {
      finish(.failure(fault("busy", "The front camera could not be switched back in")))
      return
    }
    shoot(output) { first in
      self.queue.async {
        let firstAt = CACurrentMediaTime()
        guard self.alive(id) else {
          finish(.failure(self.closedDuringCapture()))
          return
        }
        guard case .success(let frontData) = first else {
          if case .failure(let e) = first { finish(.failure(e)) }
          return
        }
        guard self.useInput(session, self.backInput) else {
          finish(.failure(fault("busy", "The back camera could not be switched in")))
          return
        }
        self.shoot(output) { second in
          self.queue.async {
            let gapMs = Int(((CACurrentMediaTime() - firstAt) * 1000).rounded())
            guard self.alive(id) else {
              finish(.failure(self.closedDuringCapture()))
              return
            }
            if !self.useInput(session, self.frontInput) {
              // RT44: the back input is still in. This pair is correct (front was shot with the front input in, back with
              // the back input in); the next capture's front precheck refuses busy until the swap succeeds.
            }
            var stored: [String] = []
            do {
              let f = try self.store(frontData, side: "front")
              stored.append(f)
              let b = try self.store(second.get(), side: "back")
              stored.append(b)
              finish(.success(["front": f, "back": b, "mode": "sequential", "gapMs": gapMs]))
            } catch let e as DualCaptureException {
              for uri in stored { self.discardFile(uri) }
              finish(.failure(e))
            } catch {
              for uri in stored { self.discardFile(uri) }
              finish(.failure(fault("capture_failed", error.localizedDescription)))
            }
          }
        }
      }
    }
  }

  // Swaps to a named input (RT44), so a refused swap can never invert which camera the next shot uses. Answers true when
  // the target is already in or the swap succeeded, false when it is refused (the removed input is added back).
  private func useInput(_ session: AVCaptureSession, _ target: AVCaptureDeviceInput?) -> Bool {
    guard let frontIn = frontInput, let backIn = backInput, let into = target else { return false }
    if session.inputs.contains(into) { return true }
    let out = into === frontIn ? backIn : frontIn
    session.beginConfiguration()
    session.removeInput(out)
    guard session.canAddInput(into) else {
      session.addInput(out)
      session.commitConfiguration()
      return false
    }
    session.addInput(into)
    session.commitConfiguration()
    return true
  }

  // `waiters` holds the only strong references to the delegates (AVCapturePhotoOutput does not retain its delegate).
  private func shoot(_ output: AVCapturePhotoOutput, done: @escaping (Result<Data, DualCaptureException>) -> Void) {
    let settings = AVCapturePhotoSettings(format: [AVVideoCodecKey: AVVideoCodecType.jpeg])
    let waiter = PhotoWaiter(done: done)
    waiters.append(waiter)
    output.capturePhoto(with: settings, delegate: waiter)
  }

  private func underPressure() -> Bool {
    for device in [frontInput?.device, backInput?.device].compactMap({ $0 }) {
      let level = device.systemPressureState.level
      if level == .critical || level == .shutdown { return true }
    }
    return false
  }

  // MARK: - Files

  private func captureDir() throws -> URL {
    guard let caches = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first else {
      throw fault("capture_failed", "No cache directory")
    }
    return caches.appendingPathComponent("DualCapture", isDirectory: true)
  }

  // Writes one JPEG into the app cache directory (excluded from backup) and answers its file:// URI.
  private func store(_ data: Data?, side: String) throws -> String {
    guard let data = data else { throw fault("capture_failed", "The \(side) photo is missing") }
    let dir = try captureDir()
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
    let file = dir.appendingPathComponent("\(UUID().uuidString)-\(side).jpg")
    try data.write(to: file, options: .atomic)
    return file.absoluteString
  }

  // Deletes a file:// URI only when it names a file directly inside Caches/DualCapture/.
  private func discardFile(_ uri: String) {
    guard let url = URL(string: uri), url.isFileURL, let dir = try? captureDir() else { return }
    let file = url.standardizedFileURL.resolvingSymlinksInPath()
    let parent = file.deletingLastPathComponent().path
    guard parent == dir.standardizedFileURL.resolvingSymlinksInPath().path else { return }
    try? FileManager.default.removeItem(at: file)
  }

  // MARK: - Observers

  private func observeApp() {
    let center = NotificationCenter.default
    for name in [UIApplication.willResignActiveNotification, UIApplication.didEnterBackgroundNotification] {
      observers.append(center.addObserver(forName: name, object: nil, queue: nil) { [weak self] _ in
        guard let self = self else { return }
        self.queue.async { self.closeSession() }
      })
    }
  }

  private var sessionObservers: [NSObjectProtocol] = []

  private func observeSession() {
    guard let session = session else { return }
    let center = NotificationCenter.default
    sessionObservers.append(center.addObserver(
      forName: AVCaptureSession.wasInterruptedNotification, object: session, queue: nil
    ) { [weak self] note in
      guard let self = self else { return }
      let raw = note.userInfo?[AVCaptureSessionInterruptionReasonKey] as? Int
      let reason = raw.flatMap { AVCaptureSession.InterruptionReason(rawValue: $0) }
      let code = reason == .videoDeviceNotAvailableDueToSystemPressure ? "thermal" : "busy"
      self.queue.async { self.sessionFault = code }
    })
    sessionObservers.append(center.addObserver(
      forName: AVCaptureSession.interruptionEndedNotification, object: session, queue: nil
    ) { [weak self] _ in
      guard let self = self else { return }
      self.queue.async { self.sessionFault = nil }
    })
    sessionObservers.append(center.addObserver(
      forName: AVCaptureSession.runtimeErrorNotification, object: session, queue: nil
    ) { [weak self] _ in
      guard let self = self else { return }
      self.queue.async { self.sessionFault = "capture_failed" }
    })
  }

  private func removeSessionObservers() {
    for o in sessionObservers { NotificationCenter.default.removeObserver(o) }
    sessionObservers.removeAll()
  }

  private func removeObservers() {
    for o in observers { NotificationCenter.default.removeObserver(o) }
    observers.removeAll()
    removeSessionObservers()
  }
}
