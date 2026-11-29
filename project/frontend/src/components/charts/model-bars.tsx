"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Model } from "@/lib/api";

/** Grouped ROC-AUC / average-precision bars, themed with design tokens. */
export function ModelBars({ models }: { models: Model[] }) {
  const data = models.map((model) => ({
    name: model.name,
    target: model.target,
    "ROC-AUC": Number(model.metrics.roc_auc.toFixed(4)),
    "Avg precision": Number(model.metrics.average_precision.toFixed(4)),
  }));

  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 8, right: 8, left: -18, bottom: 6 }}
          barGap={4}
        >
          <CartesianGrid
            vertical={false}
            stroke="var(--grid)"
            strokeDasharray="3 4"
          />
          <XAxis
            dataKey="name"
            tickLine={false}
            axisLine={false}
            interval={0}
            height={44}
            tick={{
              fontSize: 10,
              fill: "var(--muted)",
            }}
            tickFormatter={(value: string) => value.replace(" payments", "")}
          />
          <YAxis
            domain={[0, 1]}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 10, fill: "var(--subtle)" }}
          />
          <Tooltip
            cursor={{ fill: "var(--sunken)", opacity: 0.6 }}
            contentStyle={{
              background: "var(--raised)",
              border: "1px solid var(--line)",
              borderRadius: 10,
              boxShadow: "var(--shadow-pop)",
              fontSize: 12,
              color: "var(--fg)",
            }}
            labelStyle={{ color: "var(--fg)", fontWeight: 600 }}
            itemStyle={{ color: "var(--muted)" }}
          />
          <Bar
            dataKey="ROC-AUC"
            fill="var(--brand)"
            radius={[3, 3, 0, 0]}
            maxBarSize={40}
          />
          <Bar
            dataKey="Avg precision"
            fill="var(--accent)"
            fillOpacity={0.55}
            radius={[3, 3, 0, 0]}
            maxBarSize={40}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
