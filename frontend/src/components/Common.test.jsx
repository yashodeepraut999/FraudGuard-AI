import React from "react";
import { it, expect, vi, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { Transactions, Bars } from "./Common";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it("displays API data and follows a transaction", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      json: async () => ({
        items: [
          {
            transaction_id: "TXN-UNITTEST",
            merchant: "Test Store",
            risk_level: "High",
            risk_score: 91,
            amount: 75.11,
            prediction: true,
          },
        ],
        total: 1,
      }),
    })),
  );
  render(<Transactions risk="High" interval={0} />);
  fireEvent.click(await screen.findByText("Test Store"));
  expect(location.hash).toBe("#detail/TXN-UNITTEST");
  expect(screen.getByText("91")).toBeTruthy();
  expect(fetch.mock.calls[0][0]).toContain("risk=High");
});
it("displays server failures", async () => {
  vi.stubGlobal("fetch", async () => ({
    ok: false,
    json: async () => ({ detail: "Service offline" }),
  }));
  render(<Transactions interval={0} />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Service offline",
  );
});
it("shows both signs of feature contributions", () => {
  render(
    <Bars
      signed
      items={[
        [1, -0.03],
        [2, 0.07],
      ]}
    />,
  );
  expect(screen.getByText("-0.0300")).toBeTruthy();
  expect(screen.getByText("+0.0700")).toBeTruthy();
});
