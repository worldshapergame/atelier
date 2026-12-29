package com.brainiac.atelier

import android.service.wallpaper.WallpaperService
import android.util.Log
import android.view.SurfaceHolder
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.min

/** Runs the senses 120 times a second as the real wallpaper would, and writes the table to the log twice a second. */
class Probe : WallpaperService() {
    override fun onCreateEngine(): Engine = object : Engine() {
        @Volatile private var seen = false

        override fun onVisibilityChanged(visible: Boolean) {
            if (visible == seen) return
            seen = visible
            if (visible) { val h = Senses.start(this@Probe); thread(name = "picture") { picture(h) } } else Senses.stop()
        }

        override fun onSurfaceDestroyed(holder: SurfaceHolder) { onVisibilityChanged(false) }

        private fun picture(h: Long) {
            val last = FloatArray(96)
            var n = 0L
            // The largest step between two pictures since the last line, the short way round for the phases.
            var most = 0f
            var where = 0
            while (seen) {
                frame_native(h, System.nanoTime() / 1e9)
                for (i in 0 until 96) {
                    val v = value_native(h, i)
                    var d = abs(v - last[i])
                    if (i / 4 == 13 || i == 25 || i == 56) d = min(d, 1 - d)
                    if (n > 0 && d > most) { most = d; where = i }
                    last[i] = v
                }
                if (n++ % 60 == 0L) {
                    Log.i("probe", last.joinToString(" ") { String.format(Locale.ROOT, "%.4f", it) } + " | $most $where")
                    most = 0f
                }
                if (n % 1200 == 1L) Log.i("probe-report", Senses.report())
                Thread.sleep(8)
            }
        }
    }

    companion object { init { System.loadLibrary("atelier") } }
}

private external fun frame_native(h: Long, time: Double)
private external fun value_native(h: Long, i: Int): Float
