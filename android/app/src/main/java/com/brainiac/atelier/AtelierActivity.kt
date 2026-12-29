package com.brainiac.atelier

import android.app.Activity
import android.app.ActivityManager
import android.app.ApplicationExitInfo
import android.app.WallpaperManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ComponentName
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowInsets
import android.view.WindowManager
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.Switch
import android.widget.TextView
import android.widget.Toast

/** The same picture as the wallpaper, over the whole screen. It answers to fingers like the wallpaper does; a short tap also shows or hides the buttons. */
class AtelierActivity : Activity(), SurfaceHolder.Callback {
    private var place = -1
    private lateinit var box: LinearLayout
    private lateinit var numbers: TextView
    private lateinit var modes: Button
    private lateinit var first: LinearLayout
    private lateinit var second: LinearLayout
    private val switches = arrayOfNulls<Switch>(3)

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        Painter.begin(this)
        place = Painter.take()
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.setDecorFitsSystemWindows(false)
        val root = FrameLayout(this)
        val picture = SurfaceView(this)
        picture.holder.addCallback(this)
        picture.contentDescription = "Atelier"
        root.addView(picture, FrameLayout.LayoutParams(-1, -1))
        picture.setOnClickListener { box.visibility = if (box.visibility == View.VISIBLE) View.GONE else View.VISIBLE; tell() }
        picture.setOnTouchListener { view, e -> touch(view, e) }

        box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(16), dp(20), dp(16))
            background = GradientDrawable().apply { setColor(0xB8101014.toInt()); cornerRadius = dp(24).toFloat() }
        }
        numbers = TextView(this).apply { setTextColor(Color.WHITE); textSize = 14f; setLineSpacing(0f, 1.15f) }
        modes = button("") { dream(this, !dream(this)); name() }
        name()
        first = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        first.addView(numbers)
        first.addView(modes)
        first.addView(button("Set as wallpaper") { set() })
        first.addView(button("Sliders and auto-drag") { SlidersScreen(this, box).show() })
        first.addView(button("More senses") { page(true) })
        first.addView(button("Copy report") { copy() })
        second = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        second.addView(words("These three need your permission. They only work while the picture can be seen. Nothing is kept, and nothing can be sent: this app has no way to the internet.", 14f))
        sense(Asked.HEIGHT, "Height", "How high you are, from the location. Only the metres are read, never where you are.")
        sense(Asked.STEPS, "Steps", "How many steps the phone has counted.")
        sense(Asked.EAR, "Loudness", "How loud the room is: one number. The sound itself is wiped at once. Android shows its green dot meanwhile.")
        second.addView(button("Back") { page(false) })
        box.addView(first)
        box.addView(second)
        page(false)
        val low = FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM)
        root.addView(box, low)
        root.setOnApplyWindowInsetsListener { _, insets ->
            val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
            low.setMargins(dp(16) + bars.left, 0, dp(16) + bars.right, dp(16) + bars.bottom)
            box.layoutParams = low
            insets
        }
        setContentView(root)
        window.insetsController?.setSystemBarsAppearance(0, android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS)
        tell()
    }

    private var downAt = 0L
    private var downX = 0f
    private var downY = 0f
    private var still = false

    /** Every finger goes to the picture. Only a short tap that stays in its place is a click too. */
    private fun touch(view: View, e: MotionEvent): Boolean {
        Painter.touch(place, e, view.width, view.height)
        val reach = ViewConfiguration.get(this).scaledTouchSlop
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> { downAt = e.eventTime; downX = e.x; downY = e.y; still = true }
            MotionEvent.ACTION_POINTER_DOWN -> still = false
            MotionEvent.ACTION_MOVE -> if (kotlin.math.hypot(e.x - downX, e.y - downY) > reach) still = false
            MotionEvent.ACTION_UP -> if (still && e.eventTime - downAt < 300) view.performClick()
        }
        return true
    }

    // ── The senses that need a yes ──────────────────────────────────────────────────────

    private fun page(senses: Boolean) {
        first.visibility = if (senses) View.GONE else View.VISIBLE
        second.visibility = if (senses) View.VISIBLE else View.GONE
    }

    private fun words(text: String, size: Float) = TextView(this).apply { this.text = text; setTextColor(Color.WHITE); textSize = size; setPadding(0, 0, 0, dp(6)) }

    private fun sense(which: Int, title: String, about: String) {
        val one = Switch(this).apply {
            text = title; textSize = 16f; setTextColor(Color.WHITE); minHeight = dp(48)
            isChecked = Asked.on(this@AtelierActivity, which)
            setOnClickListener { ask(which, isChecked) }
        }
        switches[which] = one
        second.addView(one, LinearLayout.LayoutParams(-1, -2))
        second.addView(words(about, 12f))
    }

    /** Android is asked in the moment its owner turns a sense on, and never before. */
    private fun ask(which: Int, yes: Boolean) {
        if (!yes || Asked.allowed(this, which)) { Asked.turn(this, which, yes); show() } else requestPermissions(Asked.permissions(which), which)
    }

    override fun onRequestPermissionsResult(which: Int, permissions: Array<out String>, answers: IntArray) {
        if (which !in switches.indices || permissions.isEmpty()) { show(); return }
        val yes = Asked.allowed(this, which)
        Asked.turn(this, which, yes)
        show()
        if (!yes) Toast.makeText(this, if (which == Asked.HEIGHT) "Without the exact location there is no height. It stays off." else "Not allowed. It stays off, and all else goes on.", Toast.LENGTH_LONG).show()
    }

    private fun show() { for (i in switches.indices) switches[i]?.isChecked = Asked.on(this, i) }

    private fun name() { modes.text = if (dream(this)) "Mode: Dream" else "Mode: Fractal" }
    private fun dp(n: Int) = (n * resources.displayMetrics.density + 0.5f).toInt()
    private fun button(words: String, act: () -> Unit) = Button(this).apply {
        text = words; isAllCaps = false; minHeight = dp(48)
        layoutParams = LinearLayout.LayoutParams(-1, -2)
        setOnClickListener { act() }
    }

    /** The first numbers of the report, once a second while the buttons are there. */
    private val again = Runnable { tell() }
    private fun tell() {
        numbers.removeCallbacks(again)
        if (box.visibility == View.VISIBLE) Painter.report { all ->
            val few = all.lines().filter { it.startsWith("ATELIER") || it.startsWith("Pictures a second") || it.startsWith("Calculated") || it.startsWith("Problem") }
            runOnUiThread { if (few.isNotEmpty()) numbers.text = few.joinToString("\n") }
        }
        numbers.postDelayed(again, 1000)
    }

    private fun copy() = Painter.report { all ->
        val text = all + Senses.report() + Asked.report(this) + ends()
        android.util.Log.i("atelier-report", text)
        runOnUiThread {
            getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Atelier report", text))
            Toast.makeText(this, "Report copied", Toast.LENGTH_SHORT).show()
        }
    }

    /** Did the app end badly lately? Android remembers it. */
    private fun ends(): String {
        val bad = setOf(ApplicationExitInfo.REASON_CRASH, ApplicationExitInfo.REASON_CRASH_NATIVE, ApplicationExitInfo.REASON_ANR, ApplicationExitInfo.REASON_LOW_MEMORY, ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE)
        val all = getSystemService(ActivityManager::class.java).getHistoricalProcessExitReasons(null, 0, 8).filter { it.reason in bad }
        return if (all.isEmpty()) "The app never ended badly.\n" else all.joinToString("") { "Ended badly: reason ${it.reason}, status ${it.status}, ${it.description}, ${java.util.Date(it.timestamp)}\n" }
    }

    private fun set() {
        val one = Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT, ComponentName(this, AtelierWallpaper::class.java))
        try { startActivity(one) } catch (_: Exception) {
            try { startActivity(Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER)) } catch (_: Exception) { Toast.makeText(this, "This phone has no page for live wallpapers", Toast.LENGTH_LONG).show() }
        }
    }

    override fun surfaceCreated(holder: SurfaceHolder) = Unit
    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) = Painter.surface(place, holder.surface, width, height)
    override fun surfaceDestroyed(holder: SurfaceHolder) = Painter.gone(place)
    override fun onStart() { super.onStart(); Painter.visible(place, true); show(); tell() }
    override fun onStop() { Painter.visible(place, false); numbers.removeCallbacks(again); super.onStop() }
    override fun onDestroy() { Painter.leave(place); super.onDestroy() }
}
