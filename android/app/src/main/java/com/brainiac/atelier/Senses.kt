package com.brainiac.atelier

import android.Manifest
import android.app.ActivityManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.hardware.TriggerEvent
import android.hardware.TriggerEventListener
import android.hardware.display.DisplayManager
import android.location.LocationManager
import android.media.AudioDeviceInfo
import android.media.AudioManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.BatteryManager
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.HandlerThread
import android.os.PowerManager
import android.os.Process
import android.os.StatFs
import android.os.SystemClock
import android.provider.Settings
import android.util.Log
import android.view.Display
import android.view.Surface
import java.time.LocalDateTime
import kotlin.math.abs

/**
 * Everything the phone can tell without asking its owner, brought to the picture.
 *
 * This file only listens and passes raw numbers on. What they mean, and how softly they move the
 * picture, is worked out in Blood (native/senses). docs/13-SENSES.md lists every source.
 *
 * [start] when a picture becomes visible, [stop] when it is hidden, once each. Several pictures may be
 * visible at a time (the wallpaper and its preview): the last [stop] ends the listening. While the screen
 * is off the sensors sleep even without [stop]. Everything here runs on a thread of its own.
 */
object Senses : SensorEventListener {
    private const val TAG = "atelier"

    /** Time between two motion readings in microseconds: while the phone moves, and once it lies still. */
    private const val MOVING_US = 20_000
    private const val STILL_US = 80_000

    /** How many sensors without a name of their own are listened to, and the most power one may draw (mA). */
    private const val MOST_OTHERS = 16
    private const val MOST_POWER = 3f

    /** Sensors with a name, and the time between their readings in microseconds (0: as fast as the motion ones). */
    private val NAMED = arrayOf(
        Named(Sensor.TYPE_GYROSCOPE, "gyro", 0),
        Named(Sensor.TYPE_ACCELEROMETER, "accel", 0),
        Named(Sensor.TYPE_GRAVITY, "gravity", 0),
        Named(Sensor.TYPE_LINEAR_ACCELERATION, "linear", 0),
        Named(Sensor.TYPE_ROTATION_VECTOR, "rotvec", 0),
        Named(Sensor.TYPE_MAGNETIC_FIELD, "magnet", 100_000),
        Named(Sensor.TYPE_PRESSURE, "pressure", 200_000),
        Named(Sensor.TYPE_LIGHT, "light", 200_000),
        Named(Sensor.TYPE_PROXIMITY, "near", 200_000),
        // These two need the permission for physical activity, and the owner's switch: see [steps].
        Named(Sensor.TYPE_STEP_COUNTER, "steps", 200_000),
        Named(Sensor.TYPE_STEP_DETECTOR, "step", 200_000),
    )

    /** The same knowledge as a named sensor in another form: listening to them as well would only cost power. */
    @Suppress("DEPRECATION")
    private val DOUBLES = intArrayOf(
        Sensor.TYPE_ORIENTATION, Sensor.TYPE_GAME_ROTATION_VECTOR, Sensor.TYPE_GEOMAGNETIC_ROTATION_VECTOR,
        Sensor.TYPE_GYROSCOPE_UNCALIBRATED, Sensor.TYPE_ACCELEROMETER_UNCALIBRATED, Sensor.TYPE_MAGNETIC_FIELD_UNCALIBRATED,
        Sensor.TYPE_ACCELEROMETER_LIMITED_AXES, Sensor.TYPE_GYROSCOPE_LIMITED_AXES,
        Sensor.TYPE_ACCELEROMETER_LIMITED_AXES_UNCALIBRATED, Sensor.TYPE_GYROSCOPE_LIMITED_AXES_UNCALIBRATED,
    )

    private val NORTHACC = key("northacc")
    private val NUDGE = key("nudge")
    private val OTHER = key("other")
    private val BATTERY = key("battery")
    private val POWER = key("power")
    private val CLOCK = key("clock")
    private val SCREEN = key("screen")
    private val AUDIO = key("audio")
    private val SYSTEM = key("system")
    private val UPTIME = key("uptime")
    private val ROOM = key("room")
    private val LINK = key("link")
    private val HEIGHT = key("height")

    /** A maker's own step counter goes by many names. None of them is listened to as a sensor without a name. */
    private val WALKERS = Regex("step|pedo|walk", RegexOption.IGNORE_CASE)

    private class Named(val type: Int, name: String, val every: Int) { val key = key(name) }

    /** One sensor this phone has and Atelier listens to. `slot` is -1 for a named one. */
    private class Heard(val sensor: Sensor, val key: Long, val every: Int, val slot: Int) {
        var on = false
        val steps = sensor.type == Sensor.TYPE_STEP_COUNTER || sensor.type == Sensor.TYPE_STEP_DETECTOR
    }

    private var users = 0
    private var senses = 0L
    private var handler: Handler? = null

    // From here on, everything belongs to the senses thread.
    private lateinit var app: Context
    private lateinit var sensors: SensorManager
    private lateinit var power: PowerManager
    private lateinit var audio: AudioManager
    private lateinit var battery: BatteryManager
    private lateinit var displays: DisplayManager
    private lateinit var activities: ActivityManager
    private var inbox = 0L
    private var heard = emptyArray<Heard>()
    private var nudgeSensor: Sensor? = null
    private var wanted = false
    private var steps = false
    private var listening = false
    private var awake = false
    private var motionEvery = MOVING_US
    private var beat = 0
    private var charging = false
    private var volts = 0f
    private var cpuAt = 0L
    private var cpuUsed = 0L
    private var headroom = 0f
    private var fieldAccuracy = -1
    private var turnAccuracy = -1

    /**
     * Begins to listen and gives the number the engine needs for `senses_update` and `senses_fill`. It is the
     * same number for as long as the app lives. 0 when the native library is not there: the picture then lives
     * without senses.
     */
    @Synchronized
    fun start(ctx: Context): Long {
        if (senses == 0L) {
            senses = try { senses_open_native() } catch (e: UnsatisfiedLinkError) { Log.e(TAG, "senses: no native library", e); 0L }
            if (senses == 0L) return 0L
        }
        val h = handler ?: Handler(HandlerThread("senses", Process.THREAD_PRIORITY_DEFAULT).apply { start() }.looper).also {
            handler = it
            val context = ctx.applicationContext ?: ctx
            it.post { prepare(context) }
        }
        users++
        if (users == 1) h.post { wanted = true; follow() }
        return senses
    }

    /** Ends what one [start] began. */
    @Synchronized
    fun stop() {
        if (users == 0) return
        users--
        if (users == 0) handler?.post { wanted = false; follow() }
    }

    /**
     * The owner's switch for the steps ([Asked]). Off, as it is until this says otherwise: the phone's step sensors are not listened to,
     * Atelier counts no steps itself, and the last count is forgotten.
     */
    @Synchronized
    fun steps(on: Boolean) { handler?.post { followSteps(on) } }

    /** What this phone has and what is listened to right now, for the app's report. */
    fun report(): String {
        val lines = StringBuilder("senses: ").append(if (listening) "listening" else "asleep")
            .append(", motion every ").append(motionEvery / 1000).append(" ms\n")
        for (h in heard) {
            lines.append(if (h.on) " + " else " - ").append(h.sensor.name).append(" (").append(h.sensor.stringType).append("), ")
                .append(h.sensor.power).append(" mA\n")
        }
        if (nudgeSensor != null) lines.append(" + significant motion\n")
        return lines.toString()
    }

    // ── What there is ───────────────────────────────────────────────────────────────────

    private fun prepare(context: Context) {
        app = context
        sensors = app.getSystemService(SensorManager::class.java)
        power = app.getSystemService(PowerManager::class.java)
        audio = app.getSystemService(AudioManager::class.java)
        battery = app.getSystemService(BatteryManager::class.java)
        displays = app.getSystemService(DisplayManager::class.java)
        activities = app.getSystemService(ActivityManager::class.java)
        inbox = senses_inbox_native(senses)

        val list = ArrayList<Heard>()
        for (n in NAMED) sensors.getDefaultSensor(n.type)?.let { list += Heard(it, n.key, n.every, -1) }
        if (list.none { it.sensor.type == Sensor.TYPE_ROTATION_VECTOR }) {
            // Next best: north without a gyroscope, or a smooth turn without north.
            val turn = sensors.getDefaultSensor(Sensor.TYPE_GEOMAGNETIC_ROTATION_VECTOR)?.let { Heard(it, key("rotvec"), 0, -1) }
                ?: sensors.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR)?.let { Heard(it, key("gamerot"), 0, -1) }
            turn?.let { list += it }
        }
        // Whatever else the maker built in, one of each kind.
        var slot = 0
        for (s in sensors.getSensorList(Sensor.TYPE_ALL)) {
            if (slot == MOST_OTHERS) break
            val known = NAMED.any { it.type == s.type } || s.type in DOUBLES || list.any { it.sensor.type == s.type }
            if (known || WALKERS.containsMatchIn(s.stringType + s.name) || s.isWakeUpSensor || s.reportingMode == Sensor.REPORTING_MODE_ONE_SHOT || s.power > MOST_POWER) continue
            list += Heard(s, OTHER, 200_000, slot++)
        }
        heard = list.toTypedArray()
        nudgeSensor = sensors.getDefaultSensor(Sensor.TYPE_SIGNIFICANT_MOTION)
        Log.i(TAG, "senses: ${heard.size} sensors: " + heard.joinToString { it.sensor.stringType.removePrefix("android.sensor.") })
    }

    // ── When to listen ──────────────────────────────────────────────────────────────────

    /** Brings the listening in line with what is wanted and whether the screen is on. */
    private fun follow() {
        if (wanted && !awake) wake() else if (!wanted && awake) sleep()
        val now = wanted && power.isInteractive
        if (now == listening) return
        listening = now
        if (now) {
            motionEvery = MOVING_US
            for (h in heard) listen(h)
            nudgeSensor?.let { sensors.requestTriggerSensor(nudged, it) }
            beat = 0
            cpuAt = 0L
            handler?.post(tick)
        } else {
            sensors.unregisterListener(this)
            for (h in heard) h.on = false
            nudgeSensor?.let { sensors.cancelTriggerSensor(nudged, it) }
            handler?.removeCallbacks(tick)
        }
        Log.i(TAG, "senses: " + if (now) "listening to ${heard.count { it.on }} of ${heard.size}" else "asleep")
    }

    /** Brings the step sensors in line with the owner's switch. */
    private fun followSteps(on: Boolean) {
        if (on == steps) return
        steps = on
        if (!on) for (h in heard) if (h.steps) { sensors.unregisterListener(this, h.sensor); h.on = false }
        senses_steps_native(inbox, on)
        if (on && listening) for (h in heard) if (h.steps) listen(h)
        Log.i(TAG, "senses: steps " + if (on) "on" else "off, the count is forgotten")
    }

    private fun listen(h: Heard) {
        if (h.steps && !steps) return
        val every = if (h.every == 0) motionEvery else h.every
        // Readings nobody waits for may come together once a second, so the processor sleeps longer.
        val late = if (h.slot >= 0) 1_000_000 else 0
        h.on = try { sensors.registerListener(this, h.sensor, every, late, handler) } catch (e: RuntimeException) { false }
    }

    private fun wake() {
        awake = true
        val filter = IntentFilter().apply {
            addAction(Intent.ACTION_BATTERY_CHANGED)
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_TIME_CHANGED)
            addAction(Intent.ACTION_TIMEZONE_CHANGED)
            addAction(Intent.ACTION_CONFIGURATION_CHANGED)
            addAction(AudioManager.RINGER_MODE_CHANGED_ACTION)
            addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
        }
        if (Build.VERSION.SDK_INT >= 33) app.registerReceiver(news, filter, null, handler, Context.RECEIVER_NOT_EXPORTED)
        else app.registerReceiver(news, filter, null, handler)
        displays.registerDisplayListener(display, handler)
        if (Build.VERSION.SDK_INT >= 29) power.addThermalStatusListener({ handler?.post(it) }, heat)
        tellScreen()
    }

    private fun sleep() {
        awake = false
        app.unregisterReceiver(news)
        displays.unregisterDisplayListener(display)
        if (Build.VERSION.SDK_INT >= 29) power.removeThermalStatusListener(heat)
    }

    // ── What comes in ───────────────────────────────────────────────────────────────────

    override fun onSensorChanged(e: SensorEvent) {
        val v = e.values
        val n = v.size
        val t = e.timestamp / 1e9
        for (h in heard) {
            if (h.sensor !== e.sensor && h.sensor.type != e.sensor.type) continue
            val a = if (n > 0) v[0] else 0f
            val b = if (n > 1) v[1] else 0f
            val c = if (n > 2) v[2] else 0f
            if (h.slot >= 0) push(OTHER, minOf(n, 3) + 1, h.slot.toFloat(), a, b, c, 0f, t)
            else if (e.sensor.type == Sensor.TYPE_PROXIMITY) push(h.key, 2, a, e.sensor.maximumRange, 0f, 0f, 0f, t)
            else push(h.key, minOf(n, 5), a, b, c, if (n > 3) v[3] else 0f, if (n > 4) v[4] else 0f, t)
            return
        }
    }

    override fun onAccuracyChanged(s: Sensor, accuracy: Int) {
        when (s.type) {
            Sensor.TYPE_MAGNETIC_FIELD -> fieldAccuracy = accuracy
            Sensor.TYPE_ROTATION_VECTOR, Sensor.TYPE_GEOMAGNETIC_ROTATION_VECTOR -> turnAccuracy = accuracy
            else -> return
        }
        // The magnetometer knows best whether its field is disturbed.
        val known = if (fieldAccuracy >= 0) fieldAccuracy else turnAccuracy
        if (known >= 0) push(NORTHACC, 1, known.toFloat())
    }

    private val nudged = object : TriggerEventListener() {
        override fun onTrigger(event: TriggerEvent) {
            push(NUDGE, 1, 1f)
            if (listening) nudgeSensor?.let { sensors.requestTriggerSensor(this, it) }
        }
    }

    private val news = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                Intent.ACTION_BATTERY_CHANGED -> tellBattery(intent)
                Intent.ACTION_SCREEN_ON, Intent.ACTION_SCREEN_OFF -> { tellScreen(); follow() }
                Intent.ACTION_TIME_CHANGED, Intent.ACTION_TIMEZONE_CHANGED -> tellClock()
                Intent.ACTION_CONFIGURATION_CHANGED -> { tellScreen(); tellRoom() }
                AudioManager.RINGER_MODE_CHANGED_ACTION -> tellAudio()
                PowerManager.ACTION_POWER_SAVE_MODE_CHANGED -> tellPower()
            }
        }
    }

    private val display = object : DisplayManager.DisplayListener {
        override fun onDisplayAdded(id: Int) {}
        override fun onDisplayRemoved(id: Int) {}
        override fun onDisplayChanged(id: Int) { if (id == Display.DEFAULT_DISPLAY) tellScreen() }
    }

    private val heat = PowerManager.OnThermalStatusChangedListener { tellSystem() }

    /** Once a second while the picture is seen: what Android does not announce by itself. */
    private val tick = object : Runnable {
        override fun run() {
            if (!listening) return
            val every = if (senses_rate_native(inbox) < 25) STILL_US else MOVING_US
            if (every != motionEvery) {
                motionEvery = every
                for (h in heard) if (h.every == 0 && h.on) { sensors.unregisterListener(this@Senses, h.sensor); listen(h) }
            }
            tellAudio()
            if (beat % 5 == 0) tellRoom()
            if (beat % 10 == 0) {
                // Asking more often than every ten seconds gives no answer.
                if (Build.VERSION.SDK_INT >= 30) headroom = power.getThermalHeadroom(0).let { if (it.isNaN()) headroom else it }
                tellClock()
                tellPower()
                push(UPTIME, 2, SystemClock.elapsedRealtime() / 1000f, SystemClock.uptimeMillis().toFloat() / SystemClock.elapsedRealtime())
            }
            if (beat % 5 == 1) tellSystem()
            if (beat % 60 == 2) { tellLink(); tellHeight() }
            beat++
            handler?.postDelayed(this, 1000)
        }
    }

    private fun tellBattery(i: Intent) {
        val plug = i.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0)
        charging = i.getIntExtra(BatteryManager.EXTRA_STATUS, 0) == BatteryManager.BATTERY_STATUS_CHARGING
        volts = i.getIntExtra(BatteryManager.EXTRA_VOLTAGE, 0) / 1000f
        push(
            BATTERY, 4,
            i.getIntExtra(BatteryManager.EXTRA_LEVEL, 0).toFloat() / i.getIntExtra(BatteryManager.EXTRA_SCALE, 100).coerceAtLeast(1),
            i.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 250) / 10f,
            if (charging) 1f else if (plug != 0) 0.5f else 0f,
            when (plug) { 0 -> 0f; BatteryManager.BATTERY_PLUGGED_USB -> 0.33f; BatteryManager.BATTERY_PLUGGED_AC -> 0.67f; else -> 1f },
        )
        tellPower()
    }

    private fun tellPower() {
        if (volts <= 0f) return
        // Makers differ in the sign and even the unit of this number: the sign comes from the charger, and no
        // phone lives on less than 10 mA, so a small number is in milliamperes already.
        val raw = battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW)
        val amps = if (raw == Int.MIN_VALUE) 0f else abs(raw.toFloat()) / if (abs(raw) < 10_000) 1e3f else 1e6f
        push(POWER, 3, volts, if (charging) amps else -amps, if (power.isPowerSaveMode) 1f else 0f)
    }

    private fun tellClock() {
        val now = LocalDateTime.now()
        push(CLOCK, 4, now.hour * 60f + now.minute, now.second + now.nano / 1e9f, now.dayOfYear.toFloat(), now.toLocalDate().lengthOfYear().toFloat())
    }

    private fun tellScreen() {
        val d = displays.getDisplay(Display.DEFAULT_DISPLAY) ?: return
        val turned = when (d.rotation) { Surface.ROTATION_90 -> 90f; Surface.ROTATION_180 -> 180f; Surface.ROTATION_270 -> 270f; else -> 0f }
        push(SCREEN, 3, turned, if (d.state == Display.STATE_ON) 1f else 0f, if (power.isInteractive) 1f else 0f)
    }

    private fun tellAudio() {
        val most = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        push(
            AUDIO, 3, audio.getStreamVolume(AudioManager.STREAM_MUSIC).toFloat() / most,
            when (audio.ringerMode) { AudioManager.RINGER_MODE_SILENT -> 0f; AudioManager.RINGER_MODE_VIBRATE -> 0.5f; else -> 1f },
            if (audio.isMusicActive) 1f else 0f,
        )
    }

    private fun tellSystem() {
        val now = SystemClock.elapsedRealtime()
        val used = Process.getElapsedCpuTime()
        val load = if (cpuAt == 0L || now <= cpuAt) 0f else (used - cpuUsed).toFloat() / (now - cpuAt)
        cpuAt = now
        cpuUsed = used
        val memory = ActivityManager.MemoryInfo().also { activities.getMemoryInfo(it) }
        val status = if (Build.VERSION.SDK_INT >= 29) power.currentThermalStatus.toFloat() else 0f
        push(SYSTEM, 4, load, status, headroom, 1f - memory.availMem.toFloat() / memory.totalMem.coerceAtLeast(1))
    }

    private fun tellRoom() {
        val bright = Settings.System.getInt(app.contentResolver, Settings.System.SCREEN_BRIGHTNESS, 128) / 255f
        val dark = app.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK == Configuration.UI_MODE_NIGHT_YES
        val phones = audio.getDevices(AudioManager.GET_DEVICES_OUTPUTS).any {
            when (it.type) {
                AudioDeviceInfo.TYPE_WIRED_HEADSET, AudioDeviceInfo.TYPE_WIRED_HEADPHONES, AudioDeviceInfo.TYPE_USB_HEADSET,
                AudioDeviceInfo.TYPE_BLUETOOTH_A2DP, AudioDeviceInfo.TYPE_HEARING_AID, AudioDeviceInfo.TYPE_BLE_HEADSET -> true
                else -> false
            }
        }
        push(ROOM, 3, bright, if (dark) 1f else 0f, if (phones) 1f else 0f)
    }

    /** The connection needs `ACCESS_NETWORK_STATE` in the manifest, which asks nobody. The free storage needs nothing. */
    private fun tellLink() {
        var kind = 0f
        var speed = 0f
        if (allowed(Manifest.permission.ACCESS_NETWORK_STATE)) {
            val net = app.getSystemService(ConnectivityManager::class.java)
            net.getNetworkCapabilities(net.activeNetwork)?.let {
                kind = if (it.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) 0.33f else if (it.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) 0.67f else 1f
                speed = it.linkDownstreamBandwidthKbps / 1000f
            }
        }
        val disk = StatFs(Environment.getDataDirectory().path)
        push(LINK, 3, kind, speed, disk.availableBytes.toFloat() / disk.totalBytes.coerceAtLeast(1))
    }

    /** Height from the last known place, for a phone without a barometer. Only if the app may know places already, and it never starts the GPS. */
    private fun tellHeight() {
        if (!allowed(Manifest.permission.ACCESS_FINE_LOCATION) && !allowed(Manifest.permission.ACCESS_COARSE_LOCATION)) return
        val places = app.getSystemService(LocationManager::class.java)
        val last = try {
            places.getProviders(true).mapNotNull { places.getLastKnownLocation(it) }.filter { it.hasAltitude() }.maxByOrNull { it.elapsedRealtimeNanos }
        } catch (e: SecurityException) { null }
        if (last != null) push(HEIGHT, 1, last.altitude.toFloat())
    }

    private fun allowed(permission: String) = app.checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED

    // ── The way into Blood ──────────────────────────────────────────────────────────────

    private fun push(key: Long, count: Int, a: Float, b: Float = 0f, c: Float = 0f, d: Float = 0f, e: Float = 0f, t: Double = SystemClock.elapsedRealtimeNanos() / 1e9) {
        senses_push_native(inbox, key, count, a, b, c, d, e, t)
    }

    /** A name of up to eight letters as one number, the first letter in the lowest byte. */
    private fun key(name: String): Long {
        var k = 0L
        for (i in name.indices) k = k or (name[i].code.toLong() shl (8 * i))
        return k
    }

    private external fun senses_open_native(): Long
    private external fun senses_inbox_native(senses: Long): Long
    private external fun senses_push_native(inbox: Long, key: Long, count: Int, a: Float, b: Float, c: Float, d: Float, e: Float, timestamp: Double): Boolean
    private external fun senses_rate_native(inbox: Long): Int
    private external fun senses_steps_native(inbox: Long, on: Boolean)
}
