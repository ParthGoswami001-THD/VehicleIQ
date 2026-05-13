"use client";
import { useState } from "react";
import {
  ComposedChart, Line, Scatter, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, ResponsiveContainer, Legend,
} from "recharts";
import { format } from "date-fns";
import { useSignalHistory } from "@/hooks/useVehicle";
import type { SignalRange } from "@/types";

const RANGES: SignalRange[] = ["1h", "24h", "7d", "30d"];

// Physics thresholds per path
const THRESHOLDS: Record<string, { warning?: number; critical?: number; warningLow?: number; criticalLow?: number }> = {
  "Vehicle.Powertrain.CombustionEngine.ECT":   { warning: 100, critical: 105 },
  "Vehicle.OBD.ControlModuleVoltage":          { warningLow: 12.8, criticalLow: 12.5 },
  "Vehicle.Powertrain.CombustionEngine.Speed": { warning: 5500, critical: 6500 },
  "Vehicle.OBD.EngineLoad":                    { warning: 95, critical: 100 },
};

const PATHS = [
  "Vehicle.Speed",
  "Vehicle.Powertrain.CombustionEngine.Speed",
  "Vehicle.Powertrain.CombustionEngine.ECT",
  "Vehicle.OBD.EngineLoad",
  "Vehicle.OBD.ControlModuleVoltage",
  "Vehicle.OBD.ThrottlePosition",
  "Vehicle.Powertrain.FuelSystem.Level",
];

const SHORT: Record<string, string> = {
  "Vehicle.Speed":                                    "Speed",
  "Vehicle.Powertrain.CombustionEngine.Speed":        "RPM",
  "Vehicle.Powertrain.CombustionEngine.ECT":          "Coolant Temp",
  "Vehicle.OBD.EngineLoad":                           "Engine Load",
  "Vehicle.OBD.ControlModuleVoltage":                 "Voltage",
  "Vehicle.OBD.ThrottlePosition":                     "Throttle",
  "Vehicle.Powertrain.FuelSystem.Level":              "Fuel Level",
};

interface Props { vin: string }

export function SignalChart({ vin }: Props) {
  const [range, setRange]   = useState<SignalRange>("24h");
  const [path, setPath]     = useState(PATHS[0]!);
  const { data, isLoading } = useSignalHistory(vin, path, range);

  const thresh = THRESHOLDS[path];

  const chartData = (data?.points ?? []).map((p) => ({
    time:      new Date(p.time).getTime(),
    value:     p.value,
    anomaly:   p.is_anomaly ? p.value : null,
    severity:  p.severity,
  }));

  const CustomDot = (props: { cx?: number; cy?: number; payload?: { anomaly: number | null } }) => {
    if (!props.payload?.anomaly) return null;
    return <circle cx={props.cx} cy={props.cy} r={4} fill="#FF3D3D" stroke="#FF3D3D40" strokeWidth={2} />;
  };

  return (
    <div className="qnx-card p-4 space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-mono text-xs font-bold tracking-wider text-qnx-text-dim">SIGNAL CHART</h2>

        {/* Signal selector */}
        <select
          value={path}
          onChange={(e) => setPath(e.target.value)}
          className="ml-auto rounded-qnx border border-qnx-border bg-qnx-surface px-2 py-1 font-mono text-xs text-qnx-text focus:qnx-focus"
        >
          {PATHS.map((p) => <option key={p} value={p}>{SHORT[p] ?? p}</option>)}
        </select>

        {/* Range selector */}
        <div className="flex gap-1">
          {RANGES.map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`
                rounded px-2 py-0.5 font-mono text-xs transition-colors
                ${range === r ? "bg-qnx-amber text-black" : "text-qnx-text-dim hover:text-qnx-text"}
              `}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="h-56 animate-pulse rounded bg-qnx-surface" />
      ) : (
        <ResponsiveContainer width="100%" height={224}>
          <ComposedChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2D4060" vertical={false} />
            <XAxis
              dataKey="time" type="number" scale="time" domain={["auto", "auto"]}
              tickFormatter={(t) => format(new Date(t), range === "1h" ? "HH:mm" : "MM/dd HH:mm")}
              tick={{ fill: "#7E95B0", fontSize: 10, fontFamily: "monospace" }}
              axisLine={false} tickLine={false}
            />
            <YAxis
              tick={{ fill: "#7E95B0", fontSize: 10, fontFamily: "monospace" }}
              axisLine={false} tickLine={false} width={40}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#1A2535", border: "1px solid #2D4060",
                borderRadius: "4px", fontFamily: "monospace", fontSize: 11,
              }}
              labelStyle={{ color: "#7E95B0" }}
              itemStyle={{ color: "#FF6D00" }}
              labelFormatter={(t) => format(new Date(t as number), "yyyy-MM-dd HH:mm:ss")}
              formatter={(v: number) => [v.toFixed(3), SHORT[path] ?? path]}
            />

            {/* Warning threshold */}
            {thresh?.warning && (
              <ReferenceLine y={thresh.warning} stroke="#FF8C00" strokeDasharray="4 4"
                label={{ value: "WARN", fill: "#FF8C00", fontSize: 9, fontFamily: "monospace" }} />
            )}
            {thresh?.critical && (
              <ReferenceLine y={thresh.critical} stroke="#FF3D3D" strokeDasharray="4 4"
                label={{ value: "CRIT", fill: "#FF3D3D", fontSize: 9, fontFamily: "monospace" }} />
            )}
            {thresh?.warningLow && (
              <ReferenceLine y={thresh.warningLow} stroke="#FF8C00" strokeDasharray="4 4" />
            )}
            {thresh?.criticalLow && (
              <ReferenceLine y={thresh.criticalLow} stroke="#FF3D3D" strokeDasharray="4 4" />
            )}

            {/* Main signal line — amber */}
            <Line
              type="monotone" dataKey="value"
              stroke="#FF6D00" strokeWidth={1.5}
              dot={false} activeDot={{ r: 3, fill: "#FF6D00" }}
              animationDuration={400}
            />

            {/* Anomalous readings — red dots */}
            <Scatter
              dataKey="anomaly" fill="#FF3D3D"
              shape={<CustomDot />}
            />
          </ComposedChart>
        </ResponsiveContainer>
      )}

      <p className="font-mono text-[10px] text-qnx-muted">
        {chartData.filter((p) => p.anomaly).length} anomalous reading
        {chartData.filter((p) => p.anomaly).length !== 1 ? "s" : ""} highlighted in red
      </p>
    </div>
  );
}
