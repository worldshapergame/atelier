package com.brainiac.atelier

import android.content.Context

/** Stand-in for part D, only as long as its Senses.kt does not exist: the phone feels nothing. */
object Senses {
    fun start(ctx: Context): Long = 0
    fun stop() = Unit
}
