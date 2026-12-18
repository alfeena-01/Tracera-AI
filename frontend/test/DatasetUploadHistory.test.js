import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import DatasetUploadHistory from "../src/components/DatasetUploadHistory.js";

function findElement(node, type) {
  if (Array.isArray(node)) {
    return node.map((child) => findElement(child, type)).find(Boolean);
  }
  if (!node || typeof node !== "object") return null;
  if (node.type === type) return node;
  return findElement(node.props?.children, type);
}

test("keeps dataset history hidden until requested", () => {
  assert.equal(
    DatasetUploadHistory({
      visible: false,
      uploads: [{ id: 1 }],
      onSelectUpload: () => {},
    }),
    null,
  );
});

test("shows only supplied account uploads and selects the chosen dataset", () => {
  const selected = [];
  const upload = {
    id: 14,
    filename: "account-a.csv",
    uploaded_at: "2026-01-01T00:00:00Z",
    included_count: 2,
    inserted: 2,
    total_amount: 250,
    assessed_count: 1,
    fraud_labels: 0,
    high_risk_count: 0,
    open_alert_count: 0,
    status: "processing",
  };
  const element = DatasetUploadHistory({
    visible: true,
    uploads: [upload],
    selectedUploadId: null,
    formatAmount: String,
    formatDate: String,
    onSelectUpload: (id) => selected.push(id),
  });
  const markup = renderToStaticMarkup(element);
  const button = findElement(element, "button");

  assert.match(markup, /account-a\.csv/);
  assert.doesNotMatch(markup, /another-account\.csv/);
  button.props.onClick();
  assert.deepEqual(selected, [14]);
});
