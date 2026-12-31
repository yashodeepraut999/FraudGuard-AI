import React, { useState, useEffect } from "react";
import { Search, Play, Pause, Save, ScanLine, ArrowLeft } from "lucide-react";
import {
  State,
  Header,
  Badge,
  Bars,
  Transactions,
  Select,
} from "../components/Common";
import { api, go, money, percent } from "../services/api";
import { useData } from "../hooks/useData";

export function Monitor({ page, arg, simulate, version, busy, demo }) {
  const high = page === "high",
    alerts = page === "alerts";
  const [q, search] = useState(page === "search" ? arg : ""),
    [risk, setRisk] = useState(high ? "High" : page === "live" ? arg : ""),
    [running, run] = useState(false);
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => simulate(1), 4000);
    return () => clearInterval(id);
  }, [running]);
  return (
    <>
      <Header
        title={
          high
            ? "High-risk transactions"
            : alerts
              ? "Fraud alerts"
              : "Live transactions"
        }
        desc={
          high
            ? "Transactions in the highest risk band at scoring time."
            : alerts
              ? "Model flags and high-risk predictions awaiting review or reviewed."
              : "New scores appear automatically every three seconds."
        }
      >
        {demo && !alerts && (
          <button
            className="primary"
            disabled={busy && !running}
            onClick={() => {
              if (!running) simulate(1);
              run(!running);
            }}
          >
            {running ? <Pause /> : <Play />}
            {running ? "Stop simulation" : "Start simulation"}
          </button>
        )}
      </Header>
      <div className="filters">
        <label className="search">
          <Search />
          <input
            placeholder="Search by ID, merchant or customer"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        {!high && (
          <Select
            label="Risk"
            value={risk}
            onChange={setRisk}
            options={{
              "": "All risk levels",
              Low: "Low risk",
              Medium: "Medium risk",
              High: "High risk",
            }}
          />
        )}
      </div>
      <Transactions
        key={q + risk}
        {...{ q, risk, version, alerts }}
        interval={3000}
      />
    </>
  );
}
function Explanation({ t }) {
  const [all, expand] = useState(false);
  return (
    <section className="panel block">
      <h2>Prediction explanation</h2>
      <div className="facts">
        <div>
          Fraud probability<strong>{percent(t.probability, 3)}</strong>
        </div>
        <div>
          Risk score<strong>{t.risk_score} / 100</strong>
        </div>
        <div>
          Prediction<strong>{t.prediction ? "Flagged" : "Clear"}</strong>
        </div>
        <Badge level={t.risk_level} />
      </div>
      <h3>Feature contributions · SHAP</h3>
      <p>
        Red increases and green decreases the model output before calibration.
        Influence alone cannot prove fraud.
      </p>
      <Bars
        items={t.explanation
          .slice(0, all ? 31 : 10)
          .map((f) => [f.feature, f.impact])}
        signed
      />
      <button className="link" onClick={() => expand(!all)}>
        {all ? "Show top 10" : "Show all features"}
      </button>
      <p>Model version · {t.version}</p>
    </section>
  );
}
export function Detail({ arg, admin, refresh }) {
  const [reload, set] = useState(0),
    state = useData("transactions/" + arg, 0, reload),
    [error, fail] = useState("");
  async function review(fraud) {
    try {
      await api("transactions/" + arg + "/feedback", "PUT", { fraud });
      set(reload + 1);
      refresh();
    } catch (e) {
      fail(e.message);
    }
  }
  return (
    <>
      <button className="link back" onClick={() => history.back()}>
        <ArrowLeft /> Back
      </button>
      <Header title="Transaction details" desc={arg} />
      <State state={state}>
        {(t) => (
          <div className="split">
            <section className="panel block">
              <h2>{t.merchant}</h2>
              <div className="big">{money(t.amount)}</div>
              {Object.entries({
                Customer: t.customer_id,
                Received: new Date(t.created_at).toLocaleString(),
                Source: t.source,
                "Alert status": t.status,
                "Known label":
                  t.label === null
                    ? "Unavailable"
                    : t.label
                      ? "Fraud"
                      : "Legitimate",
              }).map(([k, v]) => (
                <div className="pair" key={k}>
                  {k}
                  <strong>{v}</strong>
                </div>
              ))}
              {admin && (
                <>
                  <h3>Record verified label</h3>
                  <div className="actions">
                    <button onClick={() => review(true)}>Fraud</button>
                    <button onClick={() => review(false)}>Legitimate</button>
                  </div>
                  {error}
                </>
              )}
            </section>
            <Explanation t={t} />
          </div>
        )}
      </State>
    </>
  );
}
export function Detection({ demo, refresh }) {
  const [form, set] = useState(null),
    [values, edit] = useState(""),
    [result, show] = useState(),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function load(group) {
    fail("");
    show(null);
    wait(true);
    try {
      const data = demo
        ? await api("sample?group=" + group)
        : { customer_id: "", merchant: "", amount: "", seconds: "" };
      set(data);
      edit(data.values?.join(", ") || "");
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    load("Low");
  }, []);
  async function submit(save) {
    wait(true);
    fail("");
    try {
      const input = {
        ...form,
        amount: Number(form.amount),
        seconds: Number(form.seconds),
        values: values
          .trim()
          .split(/[,\s]+/)
          .map(Number),
      };
      if (
        !form.merchant ||
        !form.customer_id ||
        form.amount === "" ||
        form.seconds === "" ||
        input.values.length !== 28 ||
        !input.values.every(Number.isFinite)
      )
        throw Error("Enter all fields and exactly 28 numeric PCA values.");
      const row = await api(save ? "transactions" : "predict", "POST", input);
      if (save) {
        refresh();
        go("detail/" + row.transaction_id);
      } else show(row);
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Header
        title="Fraud detection"
        desc="Score one card event with the deployed model."
      />
      {error && <div className="error">{error}</div>}
      <div className="split">
        <section className="panel block">
          <h2>Transaction input</h2>
          {demo && (
            <>
              <p>
                Use a replay row with fictional merchant and customer details.
              </p>
              <div className="actions">
                {["Low", "Medium", "High"].map((g) => (
                  <button key={g} disabled={busy} onClick={() => load(g)}>
                    {g} sample
                  </button>
                ))}
              </div>
            </>
          )}
          {form && (
            <>
              <div className="fields">
                {Object.entries({
                  merchant: "Merchant",
                  customer_id: "Customer ID",
                  amount: "Amount (€)",
                  seconds: "Elapsed seconds",
                }).map(([k, label]) => (
                  <label key={k}>
                    {label}
                    <input
                      value={form[k]}
                      onChange={(e) => {
                        set({ ...form, [k]: e.target.value });
                        show(null);
                      }}
                    />
                  </label>
                ))}
              </div>
              <label>
                PCA inputs · V1 to V28
                <textarea
                  rows={5}
                  value={values}
                  onChange={(e) => {
                    edit(e.target.value);
                    show(null);
                  }}
                />
              </label>
              <div className="actions">
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => submit(false)}
                >
                  <ScanLine /> Predict
                </button>
                <button disabled={busy} onClick={() => submit(true)}>
                  <Save /> Score & save
                </button>
              </div>
            </>
          )}
        </section>
        {result ? (
          <Explanation t={result} />
        ) : (
          <section className="panel block placeholder">
            <ScanLine size={44} />
            <h2>{busy ? "Processing…" : "Ready to score"}</h2>
            <p>
              Predict to inspect the risk score and SHAP values. Score & save
              adds the event to transaction history.
            </p>
          </section>
        )}
      </div>
    </>
  );
}
export function Settings({ admin, health, logout }) {
  const [policy, set] = useState(),
    [msg, notify] = useState("");
  useEffect(() => {
    api("settings")
      .then(set)
      .catch((e) => notify(e.message));
  }, []);
  async function update() {
    try {
      await api("settings", "PUT", {
        low: +policy.low,
        medium: +policy.medium,
      });
      notify("Saved for future predictions.");
    } catch (e) {
      notify(e.message);
    }
  }
  return (
    <>
      <Header
        title="Settings"
        desc="Review scoring rules and your current session."
      />
      <div className="split">
        <section className="panel block">
          <h2>Risk thresholds</h2>
          <p>
            Illustrative policy for new events. These cutoffs have no banking
            validation. Model flags use a separate validation threshold.
          </p>
          {policy &&
            ["low", "medium"].map((k) => (
              <label key={k}>
                {k === "low" ? "Low" : "Medium"} risk maximum
                <input
                  disabled={!admin}
                  type="number"
                  value={policy[k]}
                  onChange={(e) => set({ ...policy, [k]: e.target.value })}
                />
              </label>
            ))}
          {admin ? (
            <button className="primary" onClick={update}>
              Save thresholds
            </button>
          ) : (
            <p>Sign in as an administrator to change risk bands.</p>
          )}
          {msg && <p role="status">{msg}</p>}
        </section>
        <section className="panel block">
          <h2>Session</h2>
          <div className="pair">
            Access<strong>{admin ? "Administrator" : "Demo analyst"}</strong>
          </div>
          <div className="pair">
            Processing<strong>{health.stream}</strong>
          </div>
          <div className="pair">
            Model<strong>{health.version}</strong>
          </div>
          <p>
            {health.demo
              ? "Risk-enriched replay of anonymized historical rows with simulated timestamps and identities. No banking network is connected."
              : "Demo replay disabled."}
          </p>
          <button onClick={logout}>Sign out</button>
        </section>
      </div>
    </>
  );
}
