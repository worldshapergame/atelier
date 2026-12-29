package com.brainiac.atelier

import android.content.res.AssetManager
import android.view.Surface

/** The entries of the engine, which is written in Blood: native/engine/phone/native.blood. Only [Painter] calls them, always from its own thread. */
object Native {
    init { System.loadLibrary("atelier") }

    /** [folder] keeps the finished shaders for the next start. The handle of a new engine, 0 when the phone cannot do it (the reason is in the log). */
    @JvmStatic external fun open(assets: AssetManager, folder: String, seed: Int): Long
    @JvmStatic external fun window(handle: Long, place: Int, surface: Surface?, width: Int, height: Int): Int
    @JvmStatic external fun look(handle: Long, place: Int, seen: Boolean): Int
    @JvmStatic external fun mode(handle: Long, dream: Boolean): Int
    @JvmStatic external fun feel(handle: Long, senses: Long): Int
    @JvmStatic external fun touch(handle: Long, place: Int, finger: Int, what: Int, x: Float, y: Float): Int
    @JvmStatic external fun tell(handle: Long, what: Int, known: Boolean, value: Float, seconds: Double): Int
    @JvmStatic external fun frame(handle: Long, nanos: Long): Int
    @JvmStatic external fun report(handle: Long): String?
    @JvmStatic external fun close(handle: Long): Int
}
