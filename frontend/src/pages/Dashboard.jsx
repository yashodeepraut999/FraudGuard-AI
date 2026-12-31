import React, { useState } from "react";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  CartesianGrid,
  Tooltip,
  XAxis,
  YAxis,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  ArrowLeftRight,
  ShieldAlert,
  TriangleAlert,
  Wallet,
  Play,
} from "lucide-react";
import { money, num, percent, go, download } from "../services/api";
import { Header, Range, Transactions, State } from "../components/Common";

function Fill({ id, color }) {
  return (
    <defs>
      <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={color} stopOpacity={0.26} />
        <stop offset="100%" stopColor={color} stopOpacity={0.01} />
      </linearGradient>
    </defs>
  );
}
function Kpi({ title, value, caption, field, series, icon: Icon, color }) {
  return (
    <section className="panel kpi" style={{ "--tone": color }}>
      <div className="label">
        <span>
          <Icon size={18} />
        </span>
        {title}
      </div>
      <div className="value">{value}</div>
      <div className="caption">{caption}</div>
      <div className="spark">
        <ResponsiveContainer>
          <AreaChart
            data={series}
            margin={{ top: 4, right: 0, bottom: 0, left: 0 }}
          >
            <Fill id={field} color={color} />
            <Area
              type="monotone"
              dataKey={field}
              stroke={color}
              strokeWidth={1.9}
              fill={"url(#" + field + ")"}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
function Trend({ data, hours }) {
  const [hidden, set] = useState({});
  const tick = (iso) =>
    new Date(iso).toLocaleString(
      "en-GB",
      hours === 168
        ? { weekday: "short", hour: "2-digit" }
        : { hour: "2-digit", minute: "2-digit" },
    );
  return (
    <section className="panel graph">
      <div className="panelhead">
        <h2>Transaction activity</h2>
        <div className="legend">
          {[
            ["total", "Transactions", "var(--brand)"],
            ["detected", "Flagged", "var(--red)"],
          ].map(([k, label, c]) => (
            <button
              key={k}
              aria-pressed={!hidden[k]}
              onClick={() => set({ ...hidden, [k]: !hidden[k] })}
            >
              <i style={{ background: c }} />
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="area">
        <ResponsiveContainer>
          <AreaChart
            data={data}
            margin={{ left: 0, right: 18, bottom: 2, top: 12 }}
          >
            <Fill id="tx" color="var(--brand)" />
            <Fill id="flag" color="var(--red)" />
            <CartesianGrid
              vertical={false}
              strokeDasharray="4 4"
              stroke="var(--line)"
            />
            <XAxis
              dataKey="time"
              tickFormatter={tick}
              tickLine={false}
              axisLine={false}
              tickMargin={12}
              minTickGap={30}
              tick={{ fontSize: 11, fill: "var(--muted)" }}
            />
            <YAxis
              width={43}
              allowDecimals={false}
              axisLine={false}
              tickLine={false}
              tickMargin={10}
              tick={{ fontSize: 11, fill: "var(--muted)" }}
            />
            <Tooltip
              labelFormatter={tick}
              contentStyle={{
                borderRadius: 12,
                background: "var(--panel)",
                border: "1px solid var(--line)",
              }}
            />
            <Area
              name="Transactions"
              type="monotone"
              dataKey="total"
              strokeWidth={2.6}
              fill="url(#tx)"
              stroke="var(--brand)"
              hide={hidden.total}
              isAnimationActive={false}
            />
            <Area
              name="Flagged"
              type="monotone"
              dataKey="detected"
              strokeWidth={2.2}
              fill="url(#flag)"
              stroke="var(--red)"
              hide={hidden.detected}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
function Risk({ data }) {
  const [active, set] = useState(null);
  const rows = Object.entries(data.risk).map(([name, value], i) => ({
    name,
    value,
    fill: ["#12b995", "#f6ac39", "#f45c72"][i],
  }));
  const selected = rows.find((r) => r.name === active);
  return (
    <section className="panel distribution">
      <div className="panelhead">
        <h2>Risk distribution</h2>
      </div>
      <div className="riskbody">
        <div className="donut">
          <ResponsiveContainer>
            <PieChart>
              <Pie
                data={data.total ? rows : [{ value: 1, fill: "#ddd" }]}
                innerRadius="73%"
                outerRadius="98%"
                dataKey="value"
                paddingAngle={2}
                cornerRadius={4}
                stroke="none"
                startAngle={90}
                endAngle={-270}
                isAnimationActive={false}
                onMouseEnter={(d) => set(d.name)}
                onMouseLeave={() => set(null)}
                onClick={(d) => d.name && go("live/" + d.name)}
              >
                {rows.map((r) => (
                  <Cell
                    key={r.name}
                    opacity={active && r.name !== active ? 0.4 : 1}
                  />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <div>
            <strong>{num(selected?.value ?? data.total)}</strong>
            {active ? active + " risk" : "Transactions"}
          </div>
        </div>
        <div className="risklist">
          {rows.map((r) => (
            <button
              key={r.name}
              onMouseEnter={() => set(r.name)}
              onMouseLeave={() => set(null)}
              onClick={() => go("live/" + r.name)}
            >
              <i style={{ background: r.fill }} />
              {r.name} risk <strong>{num(r.value)}</strong>
              <span>{percent(r.value / (data.total || 1))}</span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
export default function Dashboard({
  summary,
  hours,
  setHours,
  version,
  simulate,
  demo,
  busy,
}) {
  return (
    <>
      <Header
        title="Dashboard"
        desc="An overview of transaction activity and fraud risk."
      >
        <Range {...{ hours, setHours }} />
        {demo && (
          <button
            className="primary"
            disabled={busy}
            onClick={() => simulate(5)}
          >
            <Play size={15} fill="currentColor" />
            {busy ? "Sending…" : "Simulate"}
          </button>
        )}
      </Header>
      <State state={summary}>
        {(d) => (
          <>
            <div className="cards">
              <Kpi
                title="Total transactions"
                value={num(d.total)}
                caption={
                  hours === 1
                    ? "Last hour"
                    : hours === 24
                      ? "Last 24 hours"
                      : "Last 7 days"
                }
                field="total"
                icon={ArrowLeftRight}
                series={d.series}
                color="#6760f4"
              />
              <Kpi
                title="Fraud flags"
                value={num(d.detected)}
                caption={percent(d.rate) + " flagged"}
                field="detected"
                icon={ShieldAlert}
                series={d.series}
                color="#f35470"
              />
              <Kpi
                title="High risk"
                value={num(d.risk.High)}
                caption={percent(d.risk.High / (d.total || 1)) + " of total"}
                field="high"
                icon={TriangleAlert}
                series={d.series.map((s) => ({ ...s, high: s.risk.High }))}
                color="#ed981e"
              />
              <Kpi
                title="Total volume"
                value={money(d.volume, 0)}
                caption={percent(d.average) + " avg. fraud prob."}
                field="volume"
                icon={Wallet}
                series={d.series}
                color="#0cb497"
              />
            </div>
            <div className="charts">
              <Trend data={d.series} hours={hours} />
              <Risk data={d} />
            </div>
          </>
        )}
      </State>
      <Transactions recent hours={hours} version={version} />
      <p className="note">
        Fraud counts are model flags. Confirmation requires independent review.
      </p>
    </>
  );
}
