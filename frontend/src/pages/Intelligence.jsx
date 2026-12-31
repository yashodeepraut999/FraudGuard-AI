import React, { useState } from "react";
import { Download } from "lucide-react";
import { State, Header, Bars, Range } from "../components/Common";
import { money, num, percent, download, go } from "../services/api";
import { useData } from "../hooks/useData";

export function Intelligence({ page, summary, hours, setHours }) {
  const [filter, setFilter] = useState("");
  const reports = page === "reports";
  return (
    <>
      <Header
        title={reports ? "Fraud reports" : "Customer analytics"}
        desc={
          reports
            ? "Review model flags and export activity by time interval."
            : "Inspect volume and high-risk counts by customer ID."
        }
      >
        <Range {...{ hours, setHours }} />
      </Header>
      <State state={summary}>
        {(d) =>
          reports ? (
            <>
              <section className="panel block">
                <h2>Risk intelligence report</h2>
                <div className="facts">
                  {Object.entries({
                    "Total transactions": num(d.total),
                    "Model flags": num(d.detected),
                    "Detection rate": percent(d.rate),
                    "Average probability": percent(d.average),
                    "High risk": num(d.risk.High),
                    "Total amount": money(d.volume),
                  }).map(([k, v]) => (
                    <div key={k}>
                      {k}
                      <strong>{v}</strong>
                    </div>
                  ))}
                </div>
                <p>
                  Flag rate in the previous equal-length window ·{" "}
                  {d.previous.total ? percent(d.previous.rate) : "No data"}. The
                  replay deliberately overrepresents risk. These rates cannot
                  estimate fraud prevalence.
                </p>
                <button
                  className="primary"
                  onClick={() =>
                    download("fraudguard-report", [
                      [
                        "Start (UTC)",
                        "Transactions",
                        "Amount EUR",
                        "Flags",
                        "Flag rate",
                        "Low",
                        "Medium",
                        "High",
                        "Mean probability",
                      ],
                      ...d.series.map((r) => [
                        r.time,
                        r.total,
                        r.volume,
                        r.detected,
                        r.rate,
                        r.risk.Low,
                        r.risk.Medium,
                        r.risk.High,
                        r.average,
                      ]),
                    ])
                  }
                >
                  <Download /> Export CSV
                </button>
              </section>
              <section className="panel block">
                <h2>Flagged transactions by interval</h2>
                <Bars
                  items={d.series.map((r) => [
                    new Date(r.time).toLocaleString("en-GB", {
                      day: "2-digit",
                      hour: "2-digit",
                      minute: "2-digit",
                    }),
                    r.detected,
                  ])}
                />
              </section>
            </>
          ) : (
            <section className="panel block">
              <h2>Customer activity</h2>
              <p>
                Replay IDs are fictional aliases. Their activity is
                illustrative.
              </p>
              <input
                placeholder="Filter by customer ID"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Customer ID</th>
                      <th>Transactions</th>
                      <th>Amount</th>
                      <th>High risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.customers
                      .filter((c) =>
                        c.id.toLowerCase().includes(filter.toLowerCase()),
                      )
                      .map((c) => (
                        <tr
                          key={c.id}
                          className="clickable"
                          onClick={() => go("search/" + c.id)}
                        >
                          <td>{c.id}</td>
                          <td>{c.count}</td>
                          <td>{money(c.volume)}</td>
                          <td>{c.high}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </section>
          )
        }
      </State>
    </>
  );
}
export function Models({ summary, hours, setHours }) {
  const state = useData("models/metrics"),
    [split, set] = useState("test");
  return (
    <>
      <Header
        title="Model performance"
        desc="Chronological evaluation on the ULB card dataset."
      />
      <State state={state}>
        {(d) => (
          <>
            <section className="panel block">
              <div className="panelhead">
                <h2>{d.winner} · deployed</h2>
                <button
                  onClick={() => set(split === "test" ? "validation" : "test")}
                >
                  View {split === "test" ? "validation" : "test"}
                </button>
              </div>
              <p>
                {split === "test" ? "Test" : "Validation"} window ·{" "}
                {num(d.splits[split].rows)} transactions ·{" "}
                {d.splits[split].frauds} labeled frauds
              </p>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Model",
                        "PR-AUC (AP)",
                        "Recall",
                        "Precision",
                        "F1",
                        "ROC-AUC",
                        "FPR",
                        "FNR",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(d.models).map(([name, m]) => (
                      <tr
                        key={name}
                        className={name === d.winner ? "selected" : ""}
                      >
                        <td>{name}</td>
                        {[
                          "pr_auc",
                          "recall",
                          "precision",
                          "f1",
                          "roc_auc",
                          "fpr",
                          "fnr",
                        ].map((k) => (
                          <td key={k}>
                            {m[split][k].toFixed(k === "fpr" ? 5 : 3)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                Selected by validation average precision. Decision threshold ·{" "}
                {percent(d.models[d.winner].threshold, 2)}. Confusion matrix
                [TN, FP], [FN, TP] ·{" "}
                {JSON.stringify(d.models[d.winner][split].matrix)}
              </p>
            </section>
            <div className="split">
              <section className="panel block">
                <h2>Global importance</h2>
                <p>Top 10 features by fitted model importance</p>
                <Bars
                  items={Object.entries(d.importance)
                    .sort((a, b) => b[1] - a[1])
                    .slice(0, 10)}
                />
              </section>
              <section className="panel block">
                <div className="panelhead">
                  <h2>Monitoring</h2>
                  <Range {...{ hours, setHours }} />
                </div>
                <State state={summary}>
                  {({ monitor: m }) => (
                    <>
                      <div className="pair">
                        Amount drift · PSI
                        <strong>{m.psi?.toFixed(3) ?? "—"}</strong>
                      </div>
                      <div className="pair">
                        Labeled rows<strong>{num(m.labels)}</strong>
                      </div>
                      <div className="pair">
                        Precision / recall
                        <strong>
                          {percent(m.precision)} / {percent(m.recall)}
                        </strong>
                      </div>
                      <h3>Prediction distribution</h3>
                      <Bars
                        items={m.distribution.map((v, i) => [
                          i * 10 + "–" + (i + 1) * 10 + "%",
                          v,
                        ])}
                      />
                      <p>Replay selection affects drift and label metrics.</p>
                    </>
                  )}
                </State>
              </section>
            </div>
          </>
        )}
      </State>
    </>
  );
}
