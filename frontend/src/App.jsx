import React, { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  LayoutDashboard,
  Radio,
  ScanLine,
  ShieldAlert,
  Users,
  ChartNoAxesCombined,
  FileChartColumn,
  Settings as Cog,
  LogOut,
  Search,
  Bell,
  Moon,
  Sun,
  Menu,
  Activity,
  LoaderCircle,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import { api, go } from "./services/api";
import { useData } from "./hooks/useData";
import Dashboard from "./pages/Dashboard";
import { Monitor, Detection, Detail, Settings } from "./pages/Operations";
import { Intelligence, Models } from "./pages/Intelligence";

const sections = [
  [
    "Workspace",
    ["dashboard", "Dashboard", LayoutDashboard],
    ["live", "Live transactions", Radio],
    ["detection", "Fraud detection", ScanLine],
    ["high", "High risk", ShieldAlert],
  ],
  [
    "Intelligence",
    ["customers", "Customer analytics", Users],
    ["models", "Model performance", ChartNoAxesCombined],
    ["reports", "Fraud reports", FileChartColumn],
  ],
  ["System", ["settings", "Settings", Cog]],
];
function Brand() {
  return (
    <div className="brand">
      <div>
        <ShieldCheck size={26} strokeWidth={2.3} />
      </div>
      FraudGuard <span>AI</span>
    </div>
  );
}
function Login({ demo, onLogin }) {
  const [msg, set] = useState("");
  async function submit(e) {
    e.preventDefault();
    try {
      onLogin(
        await api(
          "auth/login",
          "POST",
          Object.fromEntries(new FormData(e.target)),
        ),
      );
    } catch (e) {
      set(e.message);
    }
  }
  return (
    <main className="login">
      <form onSubmit={submit} className="panel block">
        <Brand />
        <h1>Sign in</h1>
        <p>Access your risk intelligence workspace.</p>
        <label>
          Username
          <input name="username" autoComplete="username" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />
        </label>
        {msg && <div className="error">{msg}</div>}
        <button className="primary">Sign in</button>
        {demo && (
          <button
            type="button"
            onClick={() =>
              api("auth/demo", "POST")
                .then(onLogin)
                .catch((e) => set(e.message))
            }
          >
            Continue in demo mode
          </button>
        )}
      </form>
    </main>
  );
}
function Console({ session, logout, health }) {
  const [route, routeTo] = useState(location.hash.slice(1) || "dashboard"),
    [menu, toggle] = useState(false),
    [hours, setHours] = useState(24),
    [version, setV] = useState(0),
    [busy, wait] = useState(false),
    [message, notify] = useState(""),
    [dark, theme] = useState(localStorage.theme === "dark");
  const search = useRef(),
    timer = useRef();
  const [page, encoded = ""] = route.split("/"),
    arg = decodeURIComponent(encoded);
  const summary = useData("analytics/summary?hours=" + hours, 5000, version);
  const admin = session.role === "admin",
    demo = health.demo;
  const refresh = () => setV((v) => v + 1);
  useEffect(() => {
    function change() {
      routeTo(location.hash.slice(1) || "dashboard");
      toggle(false);
      window.scrollTo(0, 0);
    }
    function key(e) {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        search.current.focus();
      }
      if (e.key === "Escape") toggle(false);
    }
    addEventListener("hashchange", change);
    addEventListener("keydown", key);
    return () => {
      removeEventListener("hashchange", change);
      removeEventListener("keydown", key);
      clearTimeout(timer.current);
    };
  }, []);
  async function simulate(count) {
    wait(true);
    try {
      const r = await api("simulate", "POST", { count });
      notify(
        count + " replay event" + (count > 1 ? "s" : "") + " sent · " + r.mode,
      );
      setTimeout(refresh, 1200);
    } catch (e) {
      notify(e.message);
    } finally {
      wait(false);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => notify(""), 3200);
    }
  }
  const props = {
    admin,
    logout,
    summary,
    hours,
    setHours,
    page,
    arg,
    health,
    refresh,
    version,
    busy,
    simulate,
    demo,
  };
  const Page =
    {
      detection: Detection,
      detail: Detail,
      settings: Settings,
      models: Models,
      customers: Intelligence,
      reports: Intelligence,
      live: Monitor,
      high: Monitor,
      alerts: Monitor,
      search: Monitor,
    }[page] || Dashboard;
  return (
    <div className={dark ? "app dark" : "app"}>
      {menu && (
        <button
          className="scrim"
          aria-label="Close sidebar"
          onClick={() => toggle(false)}
        />
      )}
      <aside className={menu ? "open" : ""}>
        <Brand />
        <nav>
          {sections.map(([title, ...links]) => (
            <div key={title}>
              <h4>{title}</h4>
              {links.map(([key, label, Icon]) => (
                <a
                  key={key}
                  href={"#" + key}
                  className={
                    (page === "search" || page === "detail" ? "live" : page) ===
                    key
                      ? "active"
                      : ""
                  }
                >
                  <Icon size={18} />
                  {label}
                  {key === "live" && <i className="pulse" />}
                  {key === "high" && summary.data && (
                    <small>{summary.data.risk.High}</small>
                  )}
                </a>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebottom">
          <div className="system">
            <Activity size={18} />
            <div>
              {summary.error
                ? "API unavailable"
                : summary.data
                  ? "API connected"
                  : "Connecting…"}
              <small>
                {demo ? "Simulated data" : "API data"} · {health.stream}
              </small>
            </div>
          </div>
          <button onClick={logout}>
            <LogOut size={17} />
            Sign out
          </button>
        </div>
      </aside>
      <div className="work">
        <header>
          <button
            className="mobile icon"
            aria-label="Toggle menu"
            onClick={() => toggle(!menu)}
          >
            <Menu />
          </button>
          <form
            className="search"
            onSubmit={(e) => {
              e.preventDefault();
              go("search/" + encodeURIComponent(search.current.value.trim()));
              search.current.value = "";
            }}
          >
            <Search />
            <input
              ref={search}
              placeholder="Search transactions…"
              aria-label="Search transactions"
              maxLength={80}
            />
            <kbd>⌘ K</kbd>
          </form>
          <div className="right">
            <span className="mode">
              <i />
              {demo ? "Demo mode" : "Connected"}
            </span>
            <button
              className="icon"
              aria-label="Toggle theme"
              onClick={() => {
                localStorage.theme = dark ? "light" : "dark";
                theme(!dark);
              }}
            >
              {dark ? <Sun /> : <Moon />}
            </button>
            <button
              className="icon bell"
              aria-label="Fraud alerts"
              onClick={() => go("alerts")}
            >
              <Bell />
              {summary.data?.open_alerts > 0 && <i />}
            </button>
            <button className="profile" onClick={() => go("settings")}>
              <span>{admin ? "AD" : "DA"}</span>
              <div>
                {admin ? "Admin" : "Demo Analyst"}
                <small>{admin ? "Administrator" : "Risk analyst"}</small>
              </div>
            </button>
          </div>
        </header>
        <main className="content">
          <Page key={route} {...props} />
        </main>
      </div>
      {message && (
        <div className="toast" role="status">
          {message}
        </div>
      )}
    </div>
  );
}
function App() {
  const [health, ready] = useState(),
    [session, sign] = useState(JSON.parse(sessionStorage.session || "null")),
    [error, fail] = useState("");
  function enter(user) {
    sessionStorage.session = JSON.stringify(user);
    sign(user);
    sessionStorage.removeItem("out");
  }
  function logout() {
    sessionStorage.removeItem("session");
    sessionStorage.out = "1";
    sign(null);
    go("dashboard");
  }
  useEffect(() => {
    api("health")
      .then(async (h) => {
        if (h.demo && !session && !sessionStorage.out)
          enter(await api("auth/demo", "POST"));
        ready(h);
      })
      .catch((e) => fail(e.message));
    addEventListener("expired", logout);
    return () => removeEventListener("expired", logout);
  }, []);
  if (error)
    return (
      <div className="error">
        {error} <button onClick={() => location.reload()}>Retry</button>
      </div>
    );
  if (!health)
    return (
      <div className="loading">
        <LoaderCircle className="animate-spin" /> Connecting to FraudGuard…
      </div>
    );
  return session ? (
    <Console {...{ health, session, logout }} />
  ) : (
    <Login demo={health.demo} onLogin={enter} />
  );
}
createRoot(document.getElementById("root")).render(<App />);
