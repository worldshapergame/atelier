package com.brainiac.atelier

import android.app.Activity
import android.app.AlertDialog
import android.app.Dialog
import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorFilter
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.ColorDrawable
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.os.Handler
import android.os.HandlerThread
import android.view.Choreographer
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowManager
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.SeekBar
import android.widget.Switch
import android.widget.TextView
import kotlin.math.abs

/**
 * The sliders. What they are called, how far they go, what they do and how they move by themselves is all in Blood (native/settings); here is only the way to it.
 * The board belongs to the whole app: the window and the live wallpaper show the same sliders, and a finger moves both at once.
 */
object Sliders {
    init { System.loadLibrary("atelier") }

    private var board = 0L
    var desk = 0L; private set
    private var folder = ""
    private val keeper by lazy { Handler(HandlerThread("sliders").apply { start() }.looper) }
    private val keep = Runnable { save(desk, folder) }

    /** Reads what was kept, the first time. */
    @Synchronized fun begin(context: Context) {
        if (board != 0L) return
        folder = context.applicationContext.filesDir.path
        board = open(folder)
        desk = desk(board)
    }

    /** The engine [handle] listens to the sliders from now on. Only on the thread of the pictures. */
    fun join(context: Context, handle: Long) { begin(context); join(handle, board) }

    /** Keeps the sliders in the folder of the app, a moment after the last change. They never leave the phone. */
    fun keep(soon: Long = 700) { if (desk != 0L) { keeper.removeCallbacks(keep); keeper.postDelayed(keep, soon) } }

    @JvmStatic private external fun open(folder: String): Long
    @JvmStatic private external fun desk(board: Long): Long
    @JvmStatic private external fun join(handle: Long, board: Long): Int
    @JvmStatic private external fun save(desk: Long, folder: String): Boolean
    @JvmStatic external fun table(): String?
    @JvmStatic external fun place(desk: Long, i: Int): Float
    @JvmStatic external fun words(desk: Long, i: Int): String?
    @JvmStatic external fun drag(desk: Long, i: Int, place: Float)
    @JvmStatic external fun hold(desk: Long, i: Int, yes: Boolean)
    @JvmStatic external fun auto(desk: Long, on: Boolean)
    @JvmStatic external fun isAuto(desk: Long): Boolean
    /** [i] -1: all of them, and the auto-drag goes off. */
    @JvmStatic external fun home(desk: Long, i: Int)
}

/** The screen with all sliders. It lies over the lower part of the living picture, so every change can be seen at once, and fingers above it still reach the picture. */
class SlidersScreen(private val owner: Activity, private val behind: View) : Dialog(owner, android.R.style.Theme_DeviceDefault_NoActionBar), Choreographer.FrameCallback {
    private class Row(val i: Int, val group: Int, val name: String, val about: String, val usual: String, val home: Float)

    private val rows = ArrayList<Row>()                 // i -1: the head of a group
    private val heads = ArrayList<Int>()
    private val list = ListView(owner)
    private lateinit var auto: Switch
    private var tall = false
    private var shown = false
    private var beat = 0

    init {
        Sliders.begin(owner)
        for (line in (Sliders.table() ?: "").lines()) {
            val p = line.split("\t")
            if (p[0] == "g") { heads.add(rows.size); rows.add(Row(-1, heads.size - 1, p[1], p[2], "", 0f)) }
            if (p[0] == "s") rows.add(Row(p[1].toInt(), heads.size - 1, p[2], p[3], p[4], p[5].toFloat()))
        }
        setContentView(sheet())
        window?.apply {
            setBackgroundDrawable(ColorDrawable(0))
            clearFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND)
            addFlags(WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL)
            setGravity(Gravity.BOTTOM)
            setDecorFitsSystemWindows(false)
        }
        setOnDismissListener {
            behind.translationY = 0f
            Sliders.keep(0)
        }
        size()
    }

    override fun show() {
        super.show()
        behind.translationY = 100_000f                  // the buttons make room
    }

    // ── The sheet ───────────────────────────────────────────────────────────────────────

    private fun dp(n: Int) = (n * owner.resources.displayMetrics.density + 0.5f).toInt()
    private fun colour(group: Int) = Color.HSVToColor(floatArrayOf(360f * group / heads.size.coerceAtLeast(1), 0.42f, 1f))
    private fun words(size: Float, bright: Int = Color.WHITE) = TextView(owner).apply { textSize = size; setTextColor(bright) }
    private fun button(text: String, act: () -> Unit) = Button(owner).apply {
        this.text = text; isAllCaps = false; textSize = 14f; minHeight = dp(48); minimumHeight = dp(48); minWidth = 0; minimumWidth = 0; setPadding(dp(14), 0, dp(14), 0)
        setOnClickListener { act() }
    }

    private fun sheet(): View {
        // the sliders only follow the picture while somebody can see them
        val all = object : LinearLayout(owner) {
            override fun onWindowVisibilityChanged(now: Int) {
                super.onWindowVisibilityChanged(now)
                Choreographer.getInstance().removeFrameCallback(this@SlidersScreen)
                shown = now == View.VISIBLE
                if (shown) Choreographer.getInstance().postFrameCallback(this@SlidersScreen)
            }
        }.apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable().apply { setColor(0xD8101014.toInt()); val r = dp(24).toFloat(); cornerRadii = floatArrayOf(r, r, r, r, 0f, 0f, 0f, 0f) }
        }
        val top = LinearLayout(owner).apply { gravity = Gravity.CENTER_VERTICAL; setPadding(dp(20), dp(8), dp(8), 0) }
        auto = Switch(owner).apply {
            text = "Auto-drag"; textSize = 17f; setTextColor(Color.WHITE); minHeight = dp(48); setSwitchPadding(dp(10))
            isChecked = Sliders.isAuto(Sliders.desk)
            setOnClickListener { Sliders.auto(Sliders.desk, isChecked); Sliders.keep() }
        }
        top.addView(auto)
        top.addView(View(owner), LinearLayout.LayoutParams(0, 1, 1f))
        top.addView(button("Reset all") { reset() })
        top.addView(button("Taller") {}.apply { setOnClickListener { tall = !tall; text = if (tall) "Smaller" else "Taller"; size() } })
        top.addView(button("Close") { dismiss() })
        all.addView(top)

        val chips = LinearLayout(owner).apply { setPadding(dp(14), 0, dp(14), dp(4)) }
        for (g in heads.indices) chips.addView(button(rows[heads[g]].name) { list.setSelection(heads[g]) }.apply {
            setTextColor(colour(g)); background = null; contentDescription = "Go to ${rows[heads[g]].name}"
        })
        all.addView(HorizontalScrollView(owner).apply { isHorizontalScrollBarEnabled = false; addView(chips) })

        list.adapter = Lines()
        list.divider = null
        list.selector = ColorDrawable(0)
        list.clipToPadding = false
        list.itemsCanFocus = true
        all.addView(list, LinearLayout.LayoutParams(-1, 0, 1f))
        all.setOnApplyWindowInsetsListener { _, insets ->
            val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
            all.setPadding(bars.left, 0, bars.right, 0)
            list.setPadding(0, 0, 0, dp(16) + bars.bottom)
            insets
        }
        return all
    }

    /** Over a bit more than half of the picture, or nearly all of it. */
    private fun size() { window?.setLayout(-1, (owner.window.decorView.height.coerceAtLeast(dp(480)) * (if (tall) 0.90f else 0.56f)).toInt()) }

    private fun reset() {
        AlertDialog.Builder(owner, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setMessage("Put all sliders back to their defaults? The auto-drag goes off too.")
            .setPositiveButton("Reset all") { _, _ -> Sliders.home(Sliders.desk, -1); auto.isChecked = false; Sliders.keep(); follow(true) }
            .setNegativeButton("Keep them", null)
            .show()
    }

    // ── The rows ────────────────────────────────────────────────────────────────────────

    private inner class Head {
        val name = words(20f).apply { typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL); isAccessibilityHeading = true }
        val about = words(13f, 0xFFB8B8C0.toInt())
        val view = LinearLayout(owner).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(18), dp(20), dp(6)); addView(name); addView(about); tag = this@Head }
        fun show(r: Row) {
            name.text = r.name
            name.setTextColor(colour(r.group))
            val other = if (dream(owner)) "Fractal mode" else "Dream mode"
            about.text = if (r.about.startsWith(other)) "${r.about}. You are in the other mode now" else r.about
        }
    }

    private inner class Line : SeekBar.OnSeekBarChangeListener {
        var row: Row? = null
        private var held = false
        private val name = words(16f)
        private val value = words(15f)
        private val about = words(12f, 0xFFB8B8C0.toInt())
        private val back = words(18f).apply { text = "↺"; gravity = Gravity.CENTER; minWidth = dp(48); minHeight = dp(40); setOnClickListener { row?.let { Sliders.home(Sliders.desk, it.i); Sliders.keep(); follow(true) } } }
        private val track = Track()
        private val seek = SeekBar(owner).apply {
            max = STEPS; progressDrawable = track; splitTrack = false; minimumHeight = dp(40); setPadding(dp(20), dp(8), dp(20), dp(8))
            setOnSeekBarChangeListener(this@Line)
        }
        val view = LinearLayout(owner).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(6), 0, dp(4))
            val first = LinearLayout(owner).apply { gravity = Gravity.CENTER_VERTICAL; setPadding(dp(20), 0, dp(6), 0) }
            first.addView(name, LinearLayout.LayoutParams(0, -2, 1f))
            first.addView(value)
            first.addView(back)
            addView(first)
            addView(seek, LinearLayout.LayoutParams(-1, -2))
            addView(about.apply { setPadding(dp(20), 0, dp(20), 0) })
            tag = this@Line
        }

        fun show(r: Row) {
            row = r
            held = false
            val c = colour(r.group)
            name.text = r.name
            about.text = "${r.about}. Default ${r.usual}"
            seek.contentDescription = r.name
            back.contentDescription = "Reset ${r.name}"
            track.colour = c
            track.home = r.home
            seek.thumbTintList = ColorStateList.valueOf(c)
            value.setTextColor(c)
            follow(true)
        }

        /** Shows where the slider stands. [all]: the words too. */
        fun follow(all: Boolean) {
            val r = row ?: return
            val place = Sliders.place(Sliders.desk, r.i)
            val at = (place * STEPS + 0.5f).toInt()
            if (!held && seek.progress != at) seek.progress = at
            if (!all) return
            val now = Sliders.words(Sliders.desk, r.i) ?: ""
            if (value.text.toString() != now) { value.text = now; seek.stateDescription = now }
            val moved = if (abs(place - r.home) > 0.0004f) View.VISIBLE else View.INVISIBLE
            if (back.visibility != moved) back.visibility = moved
        }

        override fun onStartTrackingTouch(bar: SeekBar) { held = true; row?.let { Sliders.hold(Sliders.desk, it.i, true) } }
        override fun onStopTrackingTouch(bar: SeekBar) { held = false; row?.let { Sliders.hold(Sliders.desk, it.i, false) }; Sliders.keep() }
        override fun onProgressChanged(bar: SeekBar, at: Int, finger: Boolean) {
            val r = row ?: return
            if (!finger) return
            // close to home it falls into place
            Sliders.drag(Sliders.desk, r.i, if (abs(at / STEPS.toFloat() - r.home) < 0.012f) r.home else at / STEPS.toFloat())
            Sliders.keep()
            follow(true)
        }
    }

    private inner class Lines : BaseAdapter() {
        override fun getCount() = rows.size
        override fun getItem(at: Int): Any = rows[at]
        override fun getItemId(at: Int) = at.toLong()
        override fun getViewTypeCount() = 2
        override fun getItemViewType(at: Int) = if (rows[at].i < 0) 0 else 1
        override fun areAllItemsEnabled() = false
        override fun isEnabled(at: Int) = false
        override fun getView(at: Int, old: View?, parent: ViewGroup): View =
            if (rows[at].i < 0) ((old?.tag as? Head) ?: Head()).also { it.show(rows[at]) }.view
            else ((old?.tag as? Line) ?: Line()).also { it.show(rows[at]) }.view
    }

    private fun follow(all: Boolean) { for (k in 0 until list.childCount) (list.getChildAt(k).tag as? Line)?.follow(all) }

    /** While the app drags, the sliders on the screen move with it: only those that can be seen, and their words a few times a second. */
    override fun doFrame(now: Long) {
        if (!shown) return
        Choreographer.getInstance().postFrameCallback(this)
        beat++
        if (beat % 2 == 0) follow(beat % 12 == 0)
    }

    /** A line with a mark where home is, and filled from there to where the slider stands. */
    private inner class Track : Drawable() {
        var colour = Color.WHITE
        var home = 0f
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        override fun draw(to: Canvas) {
            val (l, w, y) = Triple(bounds.left.toFloat(), bounds.width().toFloat(), bounds.exactCenterY())
            val (at, from) = Pair(l + w * level / 10000f, l + w * home)
            paint.strokeWidth = dp(3).toFloat()
            paint.strokeCap = Paint.Cap.ROUND
            paint.color = 0x50FFFFFF
            to.drawLine(l, y, l + w, y, paint)
            paint.color = colour
            if (at != from) to.drawLine(from, y, at, y, paint)
            to.drawLine(from, y - dp(5), from, y + dp(5), paint)
        }
        override fun onLevelChange(level: Int): Boolean { invalidateSelf(); return true }
        override fun getIntrinsicHeight() = dp(16)
        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(filter: ColorFilter?) = Unit
        @Deprecated("") override fun getOpacity() = PixelFormat.TRANSLUCENT
    }

    private companion object { const val STEPS = 1000 }
}
