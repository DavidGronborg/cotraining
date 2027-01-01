// DualCapture on Android (ADR-0004; W16b, slice wp4-dual-capture-module). Thin on purpose: it binds the cameras, takes
// a front and back pair, reports facts (mode, measured gap, failure codes) and unbinds. Every rule about what a pair may
// be (the gap limit, the error mapping, one capture at a time) lives in features/capture/, where jest can test it.
//
// Hard rules (ADR-0004, AC-4.10, AC-4.11): opens only while the activity is at least RESUMED; unbinds at once when the
// activity enters the background; writes only to the app cache directory; no network, no media store, no microphone,
// no foreground service; never touches the OS camera indicator. Nothing here was compiled by an agent: the first build
// is David's (docs/spikes/S-1.md V11), and the CameraX names are V12.
//
// Session identity (review round 2, F-C1): every open and every close starts a new `sessionId`. A capture remembers the
// id it started under, and after every asynchronous step checks `alive(id)` before it binds or shoots again, so a save
// callback that lands after a background close never binds a camera. `closeSession` settles the capture in flight with
// `not_open`, and a file that arrives for a settled or closed capture is deleted at once.
//
// Sequential failure (review round 3, RT31): every exit after the back bind is attempted restores the front binding
// through `restoreFront`, or, when that bind fails too, holds a critical `busy` fault until `close`, so a failed capture
// never leaves the session unbound. Sequential `gapMs` runs from the front saved callback to the back saved callback and
// so includes the back bind (RT49).
package expo.modules.dualcapture

import android.Manifest
import android.content.Context
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import androidx.camera.core.CameraInfo
import androidx.camera.core.CameraSelector
import androidx.camera.core.CameraState
import androidx.camera.core.ConcurrentCamera
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.UseCaseGroup
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LiveData
import androidx.lifecycle.Observer
import expo.modules.interfaces.permissions.PermissionsResponse
import expo.modules.interfaces.permissions.PermissionsStatus
import expo.modules.kotlin.Promise
import expo.modules.kotlin.exception.CodedException
import expo.modules.kotlin.functions.Queues
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import java.io.File
import java.util.UUID

class DualCaptureException(code: String, message: String) : CodedException(code, message, null)

class DualCaptureModule : Module() {
  private val context: Context
    get() = appContext.reactContext ?: throw DualCaptureException("capture_failed", "The React context is gone")

  private val mainHandler = Handler(Looper.getMainLooper())

  private var provider: ProcessCameraProvider? = null
  private var frontCapture: ImageCapture? = null
  private var backCapture: ImageCapture? = null
  private var owner: LifecycleOwner? = null
  private var openMode: String? = null
  private var previewOn = false
  private var sessionId = 0L
  private var sessionFault: String? = null
  private var faultCritical = false
  private var pending: Pending? = null
  private val watched = mutableListOf<Pair<LiveData<CameraState>, Observer<CameraState>>>()

  // The capture in flight: settled once, by its own callbacks or by closeSession.
  private inner class Pending(private val promise: Promise) {
    var settled = false
      private set

    fun settle(result: Result<Map<String, Any>>) {
      if (settled) {
        result.getOrNull()?.let { discardPair(it) }
        return
      }
      settled = true
      if (pending === this) pending = null
      result.fold(
        onSuccess = { promise.resolve(it) },
        onFailure = { e ->
          promise.reject(e as? DualCaptureException ?: DualCaptureException("capture_failed", e.message ?: "Capture failed"))
        },
      )
    }
  }

  override fun definition() = ModuleDefinition {
    Name("DualCapture")

    OnActivityEntersBackground {
      closeSession()
    }

    OnDestroy {
      closeSession()
    }

    AsyncFunction("capability") { promise: Promise ->
      withProvider(promise) { p -> promise.resolve(capability(p)) }
    }.runOnQueue(Queues.MAIN)

    AsyncFunction("permissionStatus") { promise: Promise ->
      val permissions = appContext.permissions
        ?: return@AsyncFunction promise.resolve("undetermined")
      permissions.getPermissions({ result -> promise.resolve(permissionState(result)) }, Manifest.permission.CAMERA)
    }

    AsyncFunction("requestPermission") { promise: Promise ->
      val permissions = appContext.permissions
        ?: return@AsyncFunction promise.resolve("undetermined")
      permissions.askForPermissions({ result -> promise.resolve(permissionState(result)) }, Manifest.permission.CAMERA)
    }

    AsyncFunction("open") { options: Map<String, Any?>, promise: Promise ->
      val activity = appContext.currentActivity as? LifecycleOwner
      if (activity == null || !activity.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
        return@AsyncFunction promise.reject(DualCaptureException("not_active", "The app is not active"))
      }
      if (appContext.permissions?.hasGrantedPermissions(Manifest.permission.CAMERA) != true) {
        return@AsyncFunction promise.reject(DualCaptureException("permission_denied", "Camera permission is not granted"))
      }
      if (openMode != null) {
        return@AsyncFunction promise.resolve(null)
      }
      val preview = options["preview"] as? Boolean ?: false
      withProvider(promise) { p ->
        // The provider can arrive after the activity left the foreground: check again before binding.
        if (!activity.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
          return@withProvider promise.reject(DualCaptureException("not_active", "The app is not active"))
        }
        try {
          openSession(p, activity, preview)
          promise.resolve(null)
        } catch (e: DualCaptureException) {
          closeSession()
          promise.reject(e)
        } catch (e: Exception) {
          closeSession()
          promise.reject(DualCaptureException(faultOf(e), e.message ?: "The cameras could not be bound"))
        }
      }
    }.runOnQueue(Queues.MAIN)

    AsyncFunction("setPreview") { on: Boolean, promise: Promise ->
      if (openMode == null) {
        return@AsyncFunction promise.reject(DualCaptureException("not_open", "The cameras are not open"))
      }
      // D-c: no preview view exists in this slice; the flag is kept for the view a capture slice adds.
      previewOn = on
      promise.resolve(null)
    }.runOnQueue(Queues.MAIN)

    AsyncFunction("capture") { promise: Promise ->
      capture(promise)
    }.runOnQueue(Queues.MAIN)

    // Deletes photos this module wrote that the wrapper rejected (gap_exceeded, a malformed pair). Only files directly
    // inside cacheDir/DualCapture/ are touched; any other URI is ignored.
    AsyncFunction("discard") { uris: List<String>, promise: Promise ->
      for (uri in uris) discardFile(uri)
      promise.resolve(null)
    }

    AsyncFunction("close") { promise: Promise ->
      closeSession()
      promise.resolve(null)
    }.runOnQueue(Queues.MAIN)
  }

  // Facts

  private fun withProvider(promise: Promise, body: (ProcessCameraProvider) -> Unit) {
    provider?.let { return body(it) }
    val future = ProcessCameraProvider.getInstance(context)
    future.addListener({
      try {
        val p = future.get()
        provider = p
        body(p)
      } catch (e: Exception) {
        promise.reject(DualCaptureException("unsupported", e.message ?: "No camera provider"))
      }
    }, ContextCompat.getMainExecutor(context))
  }

  private fun hasLens(p: ProcessCameraProvider, selector: CameraSelector): Boolean =
    try {
      p.hasCamera(selector)
    } catch (e: Exception) {
      false
    }

  // A concurrent pair made of one front and one back camera, when the device reports one.
  private fun concurrentPair(p: ProcessCameraProvider): Pair<CameraInfo, CameraInfo>? {
    for (combo in p.availableConcurrentCameraInfos) {
      val front = combo.firstOrNull { it.lensFacing == CameraSelector.LENS_FACING_FRONT }
      val back = combo.firstOrNull { it.lensFacing == CameraSelector.LENS_FACING_BACK }
      if (front != null && back != null) return Pair(front, back)
    }
    return null
  }

  private fun capability(p: ProcessCameraProvider): String {
    val both = hasLens(p, CameraSelector.DEFAULT_FRONT_CAMERA) && hasLens(p, CameraSelector.DEFAULT_BACK_CAMERA)
    if (!both) return "none"
    return if (concurrentPair(p) != null) "simultaneous" else "sequential"
  }

  // `blocked` only when Android will not show the dialog again; a refusal that can still be asked reads `undetermined`.
  private fun permissionState(result: Map<String, PermissionsResponse>): String {
    val response = result[Manifest.permission.CAMERA] ?: return "undetermined"
    return when {
      response.status == PermissionsStatus.GRANTED -> "granted"
      response.status == PermissionsStatus.DENIED && !response.canAskAgain -> "blocked"
      else -> "undetermined"
    }
  }

  // Session (main thread)

  private fun openSession(p: ProcessCameraProvider, activity: LifecycleOwner, preview: Boolean) {
    if (capability(p) == "none") throw DualCaptureException("unsupported", "This device has no front and back camera")
    sessionId++
    sessionFault = null
    faultCritical = false
    previewOn = preview
    owner = activity
    val front = ImageCapture.Builder().setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY).build()
    val back = ImageCapture.Builder().setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY).build()
    frontCapture = front
    backCapture = back
    val pair = concurrentPair(p)
    if (pair != null) {
      unwatchAll()
      p.unbindAll()
      val concurrent = p.bindToLifecycle(
        listOf(
          ConcurrentCamera.SingleCameraConfig(
            pair.first.cameraSelector, UseCaseGroup.Builder().addUseCase(front).build(), activity,
          ),
          ConcurrentCamera.SingleCameraConfig(
            pair.second.cameraSelector, UseCaseGroup.Builder().addUseCase(back).build(), activity,
          ),
        ),
      )
      for (camera in concurrent.cameras) watch(camera.cameraInfo, activity)
      openMode = "simultaneous"
    } else {
      bindOne(p, activity, CameraSelector.DEFAULT_FRONT_CAMERA, front)
      openMode = "sequential"
    }
  }

  // Binds one camera alone. The observers of the camera it replaces are removed first (F-M4).
  private fun bindOne(p: ProcessCameraProvider, activity: LifecycleOwner, selector: CameraSelector, use: ImageCapture) {
    unwatchAll()
    p.unbindAll()
    val camera = p.bindToLifecycle(activity, selector, use)
    watch(camera.cameraInfo, activity)
  }

  // Camera state errors become the session's fault code: in use or too many open is `busy`, the rest `capture_failed`.
  // A recoverable error (CameraX retries it itself) clears when the camera reports OPEN again; a critical one stays
  // until close (F-M3).
  private fun watch(info: CameraInfo, activity: LifecycleOwner) {
    val live = info.cameraState
    val observer = Observer<CameraState> { state ->
      val error = state.error
      if (error == null) {
        if (state.type == CameraState.Type.OPEN && !faultCritical) sessionFault = null
        return@Observer
      }
      sessionFault = when (error.code) {
        CameraState.ERROR_CAMERA_IN_USE,
        CameraState.ERROR_MAX_CAMERAS_IN_USE,
        CameraState.ERROR_DO_NOT_DISTURB_MODE_ENABLED,
        CameraState.ERROR_CAMERA_DISABLED -> "busy"
        else -> "capture_failed"
      }
      if (error.type == CameraState.ErrorType.CRITICAL) faultCritical = true
    }
    live.observe(activity, observer)
    watched.add(Pair(live, observer))
  }

  private fun unwatchAll() {
    for ((live, observer) in watched) live.removeObserver(observer)
    watched.clear()
  }

  // Runs on the main thread (posts itself there otherwise). Settles the capture in flight with `not_open` before it
  // releases anything, and starts a new session id so no callback of the old session binds or shoots again.
  private fun closeSession() {
    if (Looper.myLooper() != Looper.getMainLooper()) {
      mainHandler.post { closeSession() }
      return
    }
    sessionId++
    pending?.settle(Result.failure(DualCaptureException("not_open", "The cameras were closed during the capture")))
    pending = null
    unwatchAll()
    try {
      provider?.unbindAll()
    } catch (e: Exception) {
      // Unbinding a provider whose context is gone has nothing left to release.
    }
    frontCapture = null
    backCapture = null
    owner = null
    openMode = null
    sessionFault = null
    faultCritical = false
  }

  private fun alive(id: Long): Boolean = openMode != null && sessionId == id

  // Every sequential exit after the back bind calls this before it settles, so the session is front-bound again or holds
  // a critical `busy` fault until `close` (RT31). A closed session is never rebound (F-C1).
  private fun restoreFront(p: ProcessCameraProvider, o: LifecycleOwner, front: ImageCapture, id: Long) {
    if (!alive(id)) return
    try {
      bindOne(p, o, CameraSelector.DEFAULT_FRONT_CAMERA, front)
    } catch (e: Exception) {
      sessionFault = "busy"
      faultCritical = true
    }
  }

  // Capture (main thread)

  private fun capture(promise: Promise) {
    val mode = openMode
    val front = frontCapture
    val back = backCapture
    val p = provider
    val o = owner
    if (mode == null || front == null || back == null || p == null || o == null) {
      return promise.reject(DualCaptureException("not_open", "The cameras are not open"))
    }
    sessionFault?.let { return promise.reject(DualCaptureException(it, "The camera session failed")) }
    if (pending != null) return promise.reject(DualCaptureException("busy", "A capture is already running"))
    val id = sessionId
    val job = Pending(promise)
    pending = job
    val closed = { DualCaptureException("not_open", "The cameras were closed during the capture") }
    try {
      if (mode == "simultaneous") {
        var frontFile: String? = null
        var backFile: String? = null
        var failed = false
        val settle = {
          val f = frontFile
          val b = backFile
          if (failed || job.settled) {
            // One side failed, or a close settled the capture: nothing owns a file that still arrives.
            listOfNotNull(f, b).forEach { discardFile(it) }
          } else if (f != null && b != null) {
            if (!alive(id)) {
              discardFile(f)
              discardFile(b)
              job.settle(Result.failure(closed()))
            } else {
              job.settle(Result.success(mapOf("front" to f, "back" to b, "mode" to "simultaneous", "gapMs" to 0)))
            }
          }
        }
        val fail = { e: Throwable ->
          if (!failed) {
            failed = true
            listOfNotNull(frontFile, backFile).forEach { discardFile(it) }
            job.settle(Result.failure(e))
          }
        }
        shoot(front, "front", { frontFile = it; settle() }, fail)
        shoot(back, "back", { backFile = it; settle() }, fail)
      } else {
        shoot(front, "front", { f ->
          val firstAt = SystemClock.elapsedRealtime()
          if (!alive(id)) {
            discardFile(f)
            return@shoot job.settle(Result.failure(closed()))
          }
          try {
            bindOne(p, o, CameraSelector.DEFAULT_BACK_CAMERA, back)
          } catch (e: Exception) {
            discardFile(f)
            restoreFront(p, o, front, id)
            return@shoot job.settle(
              Result.failure(DualCaptureException("busy", e.message ?: "The back camera could not be bound")),
            )
          }
          try {
            shoot(back, "back", { b ->
              val gapMs = SystemClock.elapsedRealtime() - firstAt
              if (!alive(id)) {
                discardFile(f)
                discardFile(b)
                return@shoot job.settle(Result.failure(closed()))
              }
              restoreFront(p, o, front, id)
              job.settle(Result.success(mapOf("front" to f, "back" to b, "mode" to "sequential", "gapMs" to gapMs)))
            }, { e ->
              discardFile(f)
              restoreFront(p, o, front, id)
              job.settle(Result.failure(e))
            })
          } catch (e: Exception) {
            // RT35: a synchronous throw of the back shot inside the front callback would escape to the executor and
            // leave the capture pending: settle it here, after the same cleanup as the other failure exits.
            discardFile(f)
            restoreFront(p, o, front, id)
            job.settle(Result.failure(DualCaptureException(faultOf(e), e.message ?: "Capture failed")))
          }
        }, { e -> job.settle(Result.failure(e)) })
      }
    } catch (e: Exception) {
      // A synchronous throw (a context gone, a use case refused) settles the capture at once (F-m2).
      job.settle(Result.failure(DualCaptureException(faultOf(e), e.message ?: "Capture failed")))
    }
  }

  // Takes one JPEG into the app cache directory and answers its file:// URI.
  private fun shoot(use: ImageCapture, side: String, done: (String) -> Unit, failed: (Throwable) -> Unit) {
    val dir = captureDir()
    val file = File(dir, "${UUID.randomUUID()}-$side.jpg")
    val output = ImageCapture.OutputFileOptions.Builder(file).build()
    use.takePicture(
      output,
      ContextCompat.getMainExecutor(context),
      object : ImageCapture.OnImageSavedCallback {
        override fun onImageSaved(result: ImageCapture.OutputFileResults) {
          done(Uri.fromFile(file).toString())
        }

        override fun onError(exception: ImageCaptureException) {
          file.delete()
          failed(DualCaptureException(faultOf(exception), exception.message ?: "The $side photo failed"))
        }
      },
    )
  }

  // Files

  private fun captureDir(): File = File(context.cacheDir, "DualCapture").apply { mkdirs() }

  private fun discardPair(pair: Map<String, Any>) {
    for (key in listOf("front", "back")) (pair[key] as? String)?.let { discardFile(it) }
  }

  // Deletes a file:// URI only when it names a file directly inside cacheDir/DualCapture/.
  private fun discardFile(uri: String) {
    try {
      val path = Uri.parse(uri).takeIf { it.scheme == "file" }?.path ?: return
      val file = File(path).canonicalFile
      if (file.parentFile == captureDir().canonicalFile && file.isFile) file.delete()
    } catch (e: Exception) {
      // A file that cannot be resolved or deleted is left to the OS cache eviction.
    }
  }

  private fun faultOf(e: Exception): String =
    when (e) {
      is ImageCaptureException ->
        if (e.imageCaptureError == ImageCapture.ERROR_CAMERA_CLOSED) "not_open" else "capture_failed"
      is IllegalArgumentException, is UnsupportedOperationException -> "unsupported"
      else -> "capture_failed"
    }
}
