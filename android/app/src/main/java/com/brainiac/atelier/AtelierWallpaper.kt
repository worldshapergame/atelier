package com.brainiac.atelier

import android.app.WallpaperManager
import android.os.Bundle
import android.os.SystemClock
import android.service.wallpaper.WallpaperService
import android.view.MotionEvent
import android.view.SurfaceHolder

/** The live wallpaper: hands its surface to [Painter] and says when it can be seen. */
class AtelierWallpaper : WallpaperService() {
    override fun onCreate() { super.onCreate(); Painter.begin(this) }
    override fun onCreateEngine(): Engine = Wall()

    private inner class Wall : Engine() {
        private val place = Painter.take()
        private var width = 0
        private var height = 0
        private var touched = -10_000L

        override fun onCreate(holder: SurfaceHolder) {
            super.onCreate(holder)
            setTouchEventsEnabled(true)
            setOffsetNotificationsEnabled(false)
        }
        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
            this.width = width
            this.height = height
            Painter.surface(place, holder.surface, width, height)
        }

        /** The home screen hands every touch on. */
        override fun onTouchEvent(event: MotionEvent) {
            touched = SystemClock.uptimeMillis()
            Painter.touch(place, event, width, height)
        }

        /** Some home screens only say where somebody tapped. */
        override fun onCommand(action: String?, x: Int, y: Int, z: Int, extras: Bundle?, resultRequested: Boolean): Bundle? {
            val now = SystemClock.uptimeMillis()
            if (action == WallpaperManager.COMMAND_TAP && now - touched > 1000) for (what in intArrayOf(MotionEvent.ACTION_DOWN, MotionEvent.ACTION_UP)) {
                val e = MotionEvent.obtain(now, now, what, x.toFloat(), y.toFloat(), 0)
                Painter.touch(place, e, width, height)
                e.recycle()
            }
            return null
        }
        override fun onSurfaceDestroyed(holder: SurfaceHolder) = Painter.gone(place)
        override fun onVisibilityChanged(visible: Boolean) = Painter.visible(place, visible)
        override fun onDestroy() { Painter.leave(place); super.onDestroy() }
    }
}
