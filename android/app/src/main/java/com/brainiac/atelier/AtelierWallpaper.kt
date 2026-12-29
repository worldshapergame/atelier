package com.brainiac.atelier

import android.service.wallpaper.WallpaperService
import android.view.SurfaceHolder

/** The live wallpaper: hands its surface to [Painter] and says when it can be seen. */
class AtelierWallpaper : WallpaperService() {
    override fun onCreate() { super.onCreate(); Painter.begin(this) }
    override fun onCreateEngine(): Engine = Wall()

    private inner class Wall : Engine() {
        private val place = Painter.take()

        override fun onCreate(holder: SurfaceHolder) {
            super.onCreate(holder)
            setTouchEventsEnabled(false)
            setOffsetNotificationsEnabled(false)
        }
        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) = Painter.surface(place, holder.surface, width, height)
        override fun onSurfaceDestroyed(holder: SurfaceHolder) = Painter.gone(place)
        override fun onVisibilityChanged(visible: Boolean) = Painter.visible(place, visible)
        override fun onDestroy() { Painter.leave(place); super.onDestroy() }
    }
}
