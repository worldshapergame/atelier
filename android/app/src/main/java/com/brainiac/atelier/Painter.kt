package com.brainiac.atelier

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Handler
import android.os.HandlerThread
import android.os.Process
import android.os.SystemClock
import android.util.Log
import android.view.MotionEvent
import android.view.Choreographer
import android.view.Surface
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * The one thread that makes pictures. The wallpaper and the window of the app hand their surfaces to it, and the clock of the screen wakes it.
 * It sleeps while nobody can see a picture. All thinking is done by the engine in Blood.
 */
object Painter : Choreographer.FrameCallback {
    private class Place(val surface: Surface, val width: Int, val height: Int)

    private val thread = HandlerThread("pictures", Process.THREAD_PRIORITY_DISPLAY).apply { start() }
    private val hand = Handler(thread.looper)
    private val places = arrayOfNulls<Place>(4)
    private val taken = BooleanArray(4)
    private val seen = BooleanArray(4)
    private lateinit var app: Context
    private var handle = 0L
    private var beating = false
    private var feeling = false
    private var broken = 0              // how often in a row
    private var brokenAt = 0L

    fun begin(context: Context) { app = context.applicationContext }

    /** A free place for a surface, -1 if there is none. */
    @Synchronized fun take(): Int = taken.indexOfFirst { !it }.also { if (it >= 0) taken[it] = true }
    @Synchronized private fun give(place: Int) { taken[place] = false }

    fun leave(place: Int) { if (place >= 0) wait { drop(place); see(place, false); give(place) } }

    fun surface(place: Int, surface: Surface, width: Int, height: Int) {
        if (place >= 0) wait { places[place] = Place(surface, width, height); show(place); beat() }
    }

    /** Comes back when the engine really let go of the surface: Android takes it away right after this. */
    fun gone(place: Int) { if (place >= 0) wait { drop(place) } }

    fun visible(place: Int, yes: Boolean) { if (place >= 0) hand.post { see(place, yes) } }

    fun mode() = hand.post { if (handle != 0L) Native.mode(handle, dream(app)) }

    /** Fingers on the picture in this place. The wallpaper and the window of the app both bring them here, so both answer in the same way. */
    fun touch(place: Int, e: MotionEvent, width: Int, height: Int) {
        if (place < 0 || width <= 0 || height <= 0) return
        val one = e.actionIndex
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> finger(place, e.getPointerId(one), 1, e.getX(one) / width, e.getY(one) / height)
            MotionEvent.ACTION_POINTER_UP -> finger(place, e.getPointerId(one), 0, 0f, 0f)
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> finger(place, -1, 0, 0f, 0f)
            MotionEvent.ACTION_MOVE -> for (i in 0 until e.pointerCount) finger(place, e.getPointerId(i), 2, e.getX(i) / width, e.getY(i) / height)
        }
    }

    private fun finger(place: Int, finger: Int, what: Int, x: Float, y: Float) { hand.post { if (handle != 0L) Native.touch(handle, place, finger, what, x, y) } }

    /** What [Asked] hears. null: this sense is off. */
    fun tell(what: Int, value: Float?) { hand.post { if (handle != 0L) Native.tell(handle, what, value != null, value ?: 0f, SystemClock.elapsedRealtimeNanos() / 1e9) } }

    /** The owner turned a sense on or off: all of them begin anew. */
    fun senses() = hand.post {
        if (!Asked.on(app, Asked.HEIGHT)) tell(Asked.HEIGHT, null)
        if (feeling) { deaf(); hear() }
    }

    /** Android says that the screen went off before it says that the wallpaper is hidden. The senses that need a yes do not wait for the second. */
    private val screen = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) { if (!feeling) return; if (intent.action == Intent.ACTION_SCREEN_OFF) Asked.stop() else Asked.start(app, hand) }
    }

    private fun hear() {
        feeling = true
        app.registerReceiver(screen, IntentFilter(Intent.ACTION_SCREEN_OFF).apply { addAction(Intent.ACTION_SCREEN_ON) }, null, hand)
        Native.feel(handle, Senses.start(Asked.Fence(app)))
        Asked.start(app, hand)
    }

    private fun deaf() { feeling = false; app.unregisterReceiver(screen); if (handle != 0L) Native.feel(handle, 0); Asked.stop(); Senses.stop() }

    /** The report goes to [then] on the thread of the pictures. */
    fun report(then: (String) -> Unit) { hand.post { then(if (handle != 0L) Native.report(handle) ?: "" else "") } }

    private fun wait(work: () -> Unit) {
        val done = CountDownLatch(1)
        hand.post { try { work() } finally { done.countDown() } }
        if (!done.await(4, TimeUnit.SECONDS)) Log.e("atelier", "the thread of the pictures hangs")
    }

    private fun drop(place: Int) {
        places[place] = null
        if (handle != 0L) Native.window(handle, place, null, 0, 0)
    }

    private fun show(place: Int) {
        val p = places[place] ?: return
        if (handle == 0L) open()
        if (handle != 0L && p.surface.isValid) check(Native.window(handle, place, p.surface, p.width, p.height))
    }

    private fun see(place: Int, yes: Boolean) {
        seen[place] = yes
        if (handle != 0L) Native.look(handle, place, yes)
        beat()
    }

    private fun open() {
        handle = Native.open(app.assets, app.codeCacheDir.path, (System.currentTimeMillis() / 1000).toInt())
        if (handle == 0L) return
        Native.mode(handle, dream(app))
        for (i in seen.indices) Native.look(handle, i, seen[i])
        Sliders.join(app, handle)
    }

    /** Starts or stops the clock and the senses, so that a hidden wallpaper costs nothing. */
    private fun beat() {
        val wanted = handle != 0L && places.indices.any { seen[it] && places[it] != null }
        if (wanted && !feeling) hear() else if (!wanted && feeling) { deaf(); Sliders.keep() }
        if (wanted && !beating) { beating = true; Choreographer.getInstance().postFrameCallback(this) }
        if (!wanted && beating) { beating = false; Choreographer.getInstance().removeFrameCallback(this) }
    }

    override fun doFrame(nanos: Long) {
        if (!beating) return
        Choreographer.getInstance().postFrameCallback(this)
        check(Native.frame(handle, nanos))
    }

    /** The engine says 0 when something broke, for example when Android took the chip away. Then everything starts anew after a moment, and later again. */
    private fun check(good: Int) {
        if (good != 0) return
        val old = handle
        val now = SystemClock.elapsedRealtime()
        broken = if (now - brokenAt > 60_000) 1 else broken + 1
        brokenAt = now
        Log.e("atelier", "the engine stopped, start number ${broken + 1}")
        handle = 0
        beat()
        Native.close(old)
        hand.postDelayed({
            if (handle == 0L) { places.indices.forEach { show(it) }; beat() }
        }, minOf(1000L * broken, 30_000L))
    }
}

private const val KEPT = "atelier"
fun dream(context: Context) = context.getSharedPreferences(KEPT, Context.MODE_PRIVATE).getBoolean("dream", false)
fun dream(context: Context, yes: Boolean) { context.getSharedPreferences(KEPT, Context.MODE_PRIVATE).edit().putBoolean("dream", yes).apply(); Painter.mode() }
