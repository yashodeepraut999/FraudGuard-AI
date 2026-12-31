import React from "react";
import {
  ArrowUpRight,
  ChevronRight,
  ShoppingBag,
  Plane,
  Coffee,
  Monitor,
  Book,
  Building2,
  TrainFront,
  ChevronDown,
  CalendarDays,
  LoaderCircle,
  ArrowLeft,
  ArrowRight,
} from "lucide-react";
import { money, go, num } from "../services/api";
import { useData } from "../hooks/useData";

export function State({ state, children }) {
  if (state.error)
    return (
      <div role="alert" className="error">
        {state.error} <button onClick={() => location.reload()}>Retry</button>
      </div>
    );
  if (!state.data)
    return (
      <div className="loading">
        <LoaderCircle className="animate-spin" /> Loading data…
      </div>
    );
  return children(state.data);
}
export function Select({ value, onChange, options, icon: Icon, label }) {
  return (
    <label className="select">
      {Icon && <Icon size={16} />}
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {Object.entries(options).map(([k, v]) => (
          <option key={k} value={k}>
            {v}
          </option>
        ))}
      </select>
      <ChevronDown size={14} />
    </label>
  );
}
export function Range({ hours, setHours }) {
  return (
    <Select
      icon={CalendarDays}
      value={hours}
      label="Time range"
      onChange={(v) => setHours(+v)}
      options={{ 1: "Last hour", 24: "Last 24 hours", 168: "Last 7 days" }}
    />
  );
}
export function Header({ title, desc, children }) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{desc}</p>
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}
export function Badge({ level }) {
  return (
    <span className={"badge " + level}>
      <i />
      {level} risk
    </span>
  );
}
export function Merchant({ name }) {
  const id = name.charCodeAt(0) % 7,
    Icon = [ShoppingBag, Plane, Coffee, Monitor, Book, Building2, TrainFront][
      id
    ];
  return (
    <span className="merchant">
      <span className={"store m" + id}>
        <Icon size={16} />
      </span>
      {name}
    </span>
  );
}
export function Transactions({
  recent = false,
  q = "",
  risk = "",
  hours = 0,
  alerts = false,
  flagged = false,
  version = 0,
  interval = 5000,
}) {
  const [offset, setOffset] = React.useState(0),
    limit = recent ? 6 : 12;
  const query = new URLSearchParams({
    q,
    limit,
    offset,
    hours,
    ...(risk && { risk }),
    ...(flagged && { flagged: true }),
  });
  const state = useData(
    (alerts ? "fraud/alerts" : "transactions") + "?" + query,
    interval,
    version,
  );
  return (
    <section className="panel tablepanel">
      <div className="panelhead">
        <h2>
          {recent
            ? "Recent transactions"
            : alerts
              ? "Fraud alerts"
              : "Transactions"}{" "}
          {!recent && state.data && <small>{num(state.data.total)}</small>}
        </h2>
        {recent && (
          <button className="link" onClick={() => go("live")}>
            View all <ArrowUpRight size={16} />
          </button>
        )}
      </div>
      <State state={state}>
        {({ items, total }) => (
          <>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {[
                      "Transaction ID",
                      "Merchant",
                      "Amount",
                      "Risk score",
                      "Risk level",
                      alerts ? "Status" : "Prediction",
                      "Time",
                      "",
                    ].map((t) => (
                      <th key={t}>{t}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {items.map((t) => (
                    <tr
                      key={t.transaction_id}
                      className="clickable"
                      tabIndex={0}
                      onKeyDown={(e) =>
                        e.key === "Enter" && go("detail/" + t.transaction_id)
                      }
                      onClick={() => go("detail/" + t.transaction_id)}
                    >
                      <td className="id">{t.transaction_id}</td>
                      <td>
                        <Merchant name={t.merchant} />
                      </td>
                      <td>
                        <strong>{money(t.amount)}</strong>
                      </td>
                      <td>
                        <div className={"score " + t.risk_level}>
                          <b>{t.risk_score}</b>
                          <span>
                            <i style={{ width: t.risk_score + "%" }} />
                          </span>
                        </div>
                      </td>
                      <td>
                        <Badge level={t.risk_level} />
                      </td>
                      <td>
                        {alerts ? t.status : t.prediction ? "Flagged" : "Clear"}
                      </td>
                      <td className="muted">
                        {new Date(t.created_at).toLocaleTimeString("en-GB")}
                      </td>
                      <td>
                        <ChevronRight size={16} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!items.length && (
              <p className="empty">No transactions match this view.</p>
            )}
            {!recent && (
              <div className="pager">
                <span>
                  {total ? offset + 1 : 0}–{Math.min(offset + limit, total)} of{" "}
                  {num(total)}
                </span>
                <button
                  disabled={!offset}
                  onClick={() => setOffset(offset - limit)}
                >
                  <ArrowLeft /> Previous
                </button>
                <button
                  disabled={offset + limit >= total}
                  onClick={() => setOffset(offset + limit)}
                >
                  Next <ArrowRight />
                </button>
              </div>
            )}
          </>
        )}
      </State>
    </section>
  );
}
export function Bars({ items, signed = false }) {
  const max = Math.max(...items.map((x) => Math.abs(x[1])), 1e-10);
  return (
    <div className="bars">
      {items.map(([key, v]) => (
        <div key={key}>
          <span>{key}</span>
          <div className={signed ? "track signed" : "track"}>
            <i
              style={{
                background:
                  v < 0
                    ? "var(--green)"
                    : signed
                      ? "var(--red)"
                      : "var(--brand)",
                left: signed
                  ? (v < 0 ? 50 - (50 * Math.abs(v)) / max : 50) + "%"
                  : "0%",
                width: ((signed ? 50 : 100) * Math.abs(v)) / max + "%",
              }}
            />
          </div>
          <b>
            {signed
              ? (v > 0 ? "+" : "") + v.toFixed(4)
              : v.toLocaleString("en-US", { maximumFractionDigits: 4 })}
          </b>
        </div>
      ))}
    </div>
  );
}
