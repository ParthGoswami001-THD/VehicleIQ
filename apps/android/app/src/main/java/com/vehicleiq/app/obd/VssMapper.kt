package com.vehicleiq.app.obd

/**
 * Maps raw OBD-II PID hex responses to COVESA VSS 3.0 signal paths and SI units.
 * Mirrors the Python vss_mapper.py in the backend exactly.
 */
object VssMapper {

    data class VssSignalResult(val path: String, val value: Double, val unit: String)

    private data class PidDef(
        val vssPath: String,
        val unit: String,
        val scale: Double = 1.0,
        val offset: Double = 0.0,
        val min: Double = 0.0,
        val max: Double = Double.MAX_VALUE,
    )

    private val PID_MAP = mapOf(
        "010D" to PidDef("Vehicle.Speed",                                      "km/h"),
        "010C" to PidDef("Vehicle.Powertrain.CombustionEngine.Speed",          "rpm",    scale = 0.25, max = 16383.75),
        "0105" to PidDef("Vehicle.Powertrain.CombustionEngine.ECT",            "degC",   offset = -40.0, min = -40.0, max = 215.0),
        "0111" to PidDef("Vehicle.OBD.ThrottlePosition",                       "percent", scale = 100.0 / 255.0),
        "0104" to PidDef("Vehicle.OBD.EngineLoad",                             "percent", scale = 100.0 / 255.0),
        "012F" to PidDef("Vehicle.Powertrain.FuelSystem.Level",                "percent", scale = 100.0 / 255.0),
        "0142" to PidDef("Vehicle.OBD.ControlModuleVoltage",                   "V",      scale = 1.0 / 1000.0, max = 65.535),
        "010F" to PidDef("Vehicle.Powertrain.CombustionEngine.MAF",            "degC",   offset = -40.0, min = -40.0, max = 215.0),
    )

    /** All VSS paths this mapper knows about. */
    val allPaths: Set<String> = PID_MAP.values.map { it.vssPath }.toSet()

    /**
     * Convert a raw OBD-II multi-byte response to a VSS signal.
     * [pid] is uppercase hex e.g. "010C", [rawBytes] is the A/B/C/D bytes as ints.
     */
    fun convert(pid: String, rawBytes: List<Int>): VssSignalResult? {
        val def = PID_MAP[pid.uppercase()] ?: return null
        val raw = when (rawBytes.size) {
            1 -> rawBytes[0].toDouble()
            2 -> (rawBytes[0] * 256 + rawBytes[1]).toDouble()
            else -> rawBytes[0].toDouble()
        }
        val value = (raw * def.scale + def.offset).coerceIn(def.min, def.max)
        return VssSignalResult(def.vssPath, Math.round(value * 1000) / 1000.0, def.unit)
    }

    fun pidForPath(path: String): String? =
        PID_MAP.entries.firstOrNull { it.value.vssPath == path }?.key
}
