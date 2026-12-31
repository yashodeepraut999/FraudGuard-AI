export async function api(path, method = "GET", body) {
  const session = JSON.parse(sessionStorage.getItem("session") || "null");
  const r = await fetch("/api/v1/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(session ? { Authorization: "Bearer " + session.token } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await r
    .json()
    .catch(() => ({ detail: "Invalid server response" }));
  if (r.status === 401 && session) window.dispatchEvent(new Event("expired"));
  if (!r.ok) throw Error(data.detail || "Service unavailable");
  return data;
}
export const money = (v, digits = 2) =>
  Number(v).toLocaleString("en-IE", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
export const num = (n) => Number(n).toLocaleString("en-US");
export const percent = (v, d = 1) =>
  v == null ? "—" : (100 * v).toFixed(d) + "%";
export const go = (page) => {
  location.hash = page;
};
export function download(filename, rows) {
  const quote = (v) => '"' + String(v).replaceAll('"', '""') + '"';
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([rows.map((row) => row.map(quote).join(",")).join("\n")], {
      type: "text/csv",
    }),
  );
  a.download = filename + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
