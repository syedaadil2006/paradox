import { refundOrder, getRevenueSummary } from "./orders";

test("refund works", () => {
  refundOrder("order-1");
});

test("summary has revenue", () => {
  expect(getRevenueSummary().month).toBeGreaterThan(0);
});
