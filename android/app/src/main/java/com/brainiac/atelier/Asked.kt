package com.brainiac.atelier

import android.Manifest.permission.ACCESS_COARSE_LOCATION
import android.Manifest.permission.ACCESS_FINE_LOCATION
import android.Manifest.permission.ACTIVITY_RECOGNITION
import android.Manifest.permission.RECORD_AUDIO
import android.annotation.SuppressLint
import android.content.Context
import android.content.ContextWrapper
import android.content.pm.PackageManager.PERMISSION_DENIED
import android.content.pm.PackageManager.PERMISSION_GRANTED
import android.location.Location
import android.location.LocationManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.CancellationSignal
import android.os.Handler
import android.os.PowerManager
import android.os.SystemClock
import kotlin.math.sqrt

/**
 * The three senses that Android only gives with the owner's yes. Each is off until its owner turns it on in the app, and off means off.
 *
 *  - height: one number of the location, the metres above the sea. Where the phone is, is never looked at.
 *  - steps: how many steps the phone has counted.
 *  - loudness: how strong the sound of the last tenth of a second was. One number. The sound itself is wiped at once.
 *
 * They only work while a picture can be seen. Nothing is written down, nothing is sent: the app cannot go online at all (AndroidManifest.xml asks for no INTERNET,
 * and the build refuses an app that does). docs/14-TOUCH-AND-PERMISSIONS.md.
 */
object Asked {
    // the engine knows these numbers too: ASKED_ in native/engine/studio.blood
    const val HEIGHT = 0
    const val STEPS = 1
    const val EAR = 2

    private const val RATE = 16_000
    private const val AGAIN = 10 * 60_000L          // the height is asked for this often, and Android stops looking after 30 seconds by itself

    /** What Android is asked for. The exact place, because the rough one comes without a height; Android wants both named. */
    fun permissions(sense: Int): Array<String> = when (sense) {
        HEIGHT -> arrayOf(ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION)
        STEPS -> arrayOf(ACTIVITY_RECOGNITION)
        else -> arrayOf(RECORD_AUDIO)
    }

    fun allowed(context: Context, sense: Int) = context.checkSelfPermission(permissions(sense)[0]) == PERMISSION_GRANTED

    /** Turned on in the app, and allowed by Android. */
    fun on(context: Context, sense: Int) = wish(context).getBoolean(NAMES[sense], false) && allowed(context, sense)

    /**
     * Turns a sense on or off. Off ends the listening here and now, not only with the next picture, and what was heard last is forgotten.
     * It also gives the permission back to Android (from Android 13 on, as soon as the app ends the next time).
     */
    fun turn(context: Context, sense: Int, yes: Boolean) {
        wish(context).edit().putBoolean(NAMES[sense], yes).apply()
        if (!yes) when (sense) {
            EAR -> ear?.halt()
            STEPS -> Senses.steps(false)
            else -> looking?.cancel()
        }
        if (!yes && Build.VERSION.SDK_INT >= 33 && allowed(context, sense)) context.revokeSelfPermissionsOnKill(permissions(sense).toList())
        Painter.senses()
    }

    private val NAMES = arrayOf("height", "steps", "loudness")
    private fun wish(context: Context) = context.getSharedPreferences("asked", Context.MODE_PRIVATE)

    /** For the report: which of them work. Never what they say. */
    fun report(context: Context) = "Asked for by the app: " + NAMES.indices.joinToString { i ->
        "${NAMES[i]} " + if (!on(context, i)) "off" else if (i == EAR) ear?.state ?: "asleep" else "on"
    } + "\n"

    // ── While a picture can be seen. All of it is called on the thread of the pictures ──

    @Volatile private var ear: Ear? = null
    @Volatile private var looking: CancellationSignal? = null
    private var running = false

    fun start(app: Context, hand: Handler) {
        if (running || !app.getSystemService(PowerManager::class.java).isInteractive) return         // never while the screen is off
        running = true
        Senses.steps(on(app, STEPS))
        if (on(app, EAR)) ear = Ear(app.getSystemService(PowerManager::class.java)).apply { start() }
        if (on(app, HEIGHT)) look(app, hand)
    }

    /** Nobody sees a picture any more, or the screen went off. When this comes back, the microphone is closed. (The steps end with [Senses].) */
    fun stop() {
        if (!running) return
        running = false
        ear?.let { it.halt(); it.join(500) }
        ear = null
        looking?.cancel()
        looking = null
        Painter.tell(EAR, null)
    }

    /** Takes the metres out of a location. Nothing else of it is read. */
    private fun take(place: Location?) { if (place != null && place.hasAltitude()) Painter.tell(HEIGHT, place.altitude.toFloat()) }

    @SuppressLint("MissingPermission")
    private fun look(app: Context, hand: Handler) {
        if (!running || !on(app, HEIGHT)) return
        val places = app.getSystemService(LocationManager::class.java)
        val stop = CancellationSignal()
        looking = stop
        try {
            val there = places.getProviders(true)
            take(there.mapNotNull { places.getLastKnownLocation(it) }.filter { it.hasAltitude() }.maxByOrNull { it.elapsedRealtimeNanos })
            if (LocationManager.GPS_PROVIDER in there) places.getCurrentLocation(LocationManager.GPS_PROVIDER, stop, { hand.post(it) }) { if (looking === stop && on(app, HEIGHT)) take(it) }
        } catch (_: SecurityException) { return }           // taken back in this moment: it stays quiet
        hand.postDelayed({ if (looking === stop) look(app, hand) }, AGAIN)
    }

    /** What [Senses] gets instead of the app itself: it never sees a permission for the location. The height comes from here alone. */
    class Fence(app: Context) : ContextWrapper(app) {
        override fun getApplicationContext(): Context = this
        override fun checkSelfPermission(permission: String) = if (permission == ACCESS_FINE_LOCATION || permission == ACCESS_COARSE_LOCATION) PERMISSION_DENIED else super.checkSelfPermission(permission)
    }

    /** Listens how loud it is. The sound lives in [sound] for a tenth of a second, becomes one number and is overwritten with zeros. */
    private class Ear(private val power: PowerManager) : Thread("loudness") {
        @Volatile private var go = true
        @Volatile var state = "starts"
        private var open: AudioRecord? = null

        /** From here on nothing is heard: the microphone stops at once, even in the middle of a tenth of a second. Any thread may call it. */
        @Synchronized fun halt() {
            go = false
            try { open?.stop() } catch (_: IllegalStateException) {}
        }

        /** Opens the microphone, unless [halt] was quicker. */
        @Synchronized private fun begin(recorder: AudioRecord): Boolean {
            if (!go) return false
            recorder.startRecording()
            open = recorder
            return true
        }

        @Synchronized private fun end(recorder: AudioRecord?) { open = null; recorder?.release() }

        @SuppressLint("MissingPermission")
        override fun run() {
            val sound = ShortArray(RATE / 10)
            var recorder: AudioRecord? = null
            try {
                val room = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
                recorder = AudioRecord(MediaRecorder.AudioSource.MIC, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, maxOf(room, sound.size * 4))
                if (!begin(recorder)) return
                while (go) {
                    if (!power.isInteractive) {             // Android begins to darken the screen, and says so to all only when it is dark: the microphone does not wait for that
                        recorder.stop()
                        state = "the screen is off"
                        while (go && !power.isInteractive) sleep(100)
                        if (!begin(recorder)) return
                    }
                    val n = recorder.read(sound, 0, sound.size)
                    if (n <= 0 || !go) break
                    var sum = 0.0
                    for (i in 0 until n) { val s = sound[i] / 32768.0; sum += s * s; sound[i] = 0 }
                    state = if (recorder.activeRecordingConfiguration?.isClientSilenced == true) "on, but Android keeps it silent" else "on"
                    if (go && power.isInteractive) Painter.tell(EAR, sqrt(sum / n).toFloat())
                }
            } catch (_: SecurityException) {                // not allowed: it stays quiet
            } catch (_: IllegalStateException) {            // no microphone, or somebody else has it
            } catch (_: IllegalArgumentException) {
            } finally {
                end(recorder)
                sound.fill(0)
                state = "quiet"
            }
        }
    }
}
