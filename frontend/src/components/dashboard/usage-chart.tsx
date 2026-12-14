"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { providerKeys } from "@/lib/mock-data";

const tooltipStyle = {
  background: "var(--popover)",
  border: "1px solid var(--border)",
  borderRadius: 8,
  fontSize: 12,
  color: "var(--popover-foreground)",
};

const axisProps = {
  stroke: "var(--muted-foreground)",
  fontSize: 12,
  tickLine: false,
  axisLine: false,
} as const;

export function UsageChart({
  data,
  variant = "area",
  height = 300,
}: {
  data: Record<string, string | number>[];
  variant?: "area" | "bar";
  height?: number;
}) {
  return (
    <div style={{ height }} className="w-full">
      <ResponsiveContainer width="100%" height="100%">
        {variant === "area" ? (
          <AreaChart data={data} margin={{ left: -16, right: 8, top: 8 }}>
            <defs>
              {providerKeys.map((p) => (
                <linearGradient key={p.key} id={`fill-${p.key}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={p.color} stopOpacity={0.45} />
                  <stop offset="95%" stopColor={p.color} stopOpacity={0} />
                </linearGradient>
              ))}
            </defs>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="date" {...axisProps} />
            <YAxis {...axisProps} unit="K" />
            <Tooltip contentStyle={tooltipStyle} cursor={{ stroke: "var(--border)" }} />
            <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
            {providerKeys.map((p) => (
              <Area
                key={p.key}
                type="monotone"
                dataKey={p.key}
                name={p.name}
                stackId="1"
                stroke={p.color}
                fill={`url(#fill-${p.key})`}
                strokeWidth={2}
              />
            ))}
          </AreaChart>
        ) : (
          <BarChart data={data} margin={{ left: -16, right: 8, top: 8 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="date" {...axisProps} interval="preserveStartEnd" />
            <YAxis {...axisProps} unit="K" />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "var(--muted)", opacity: 0.4 }} />
            <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
            {providerKeys.map((p) => (
              <Bar
                key={p.key}
                dataKey={p.key}
                name={p.name}
                stackId="a"
                fill={p.color}
                radius={0}
              />
            ))}
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}
