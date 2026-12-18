import { createElement as h } from "react";

export default function DatasetUploadHistory({
  visible,
  uploads,
  selectedUploadId,
  onSelectUpload,
  formatAmount,
  formatDate,
}) {
  if (!visible) return null;

  return h(
    "article",
    { className: "panel table-panel" },
    h(
      "div",
      { className: "panel-heading" },
      h("div", null,
        h("h2", null, "Dataset history"),
        h("p", null, "Select one of your uploads to work with it. Other accounts’ datasets are not shown."),
      ),
    ),
    h(
      "div",
      { className: "table-scroll" },
      h(
        "table",
        null,
        h("thead", null, h("tr", null,
          ...["CSV file", "Uploaded", "Records", "New records", "Total value", "Assessed", "Fraud", "High risk", "Open alerts", "Status", ""]
            .map((label) => h("th", { key: label || "action" }, label)),
        )),
        h(
          "tbody",
          null,
          ...uploads.map((upload) => h("tr", { key: upload.id },
            h("td", { className: "mono" }, upload.filename),
            h("td", null, formatDate(upload.uploaded_at)),
            h("td", null, upload.included_count.toLocaleString()),
            h("td", null, upload.inserted.toLocaleString()),
            h("td", null, formatAmount(upload.total_amount)),
            h("td", null, `${upload.assessed_count.toLocaleString()} / ${upload.included_count.toLocaleString()}`),
            h("td", null, upload.fraud_labels.toLocaleString()),
            h("td", null, upload.high_risk_count.toLocaleString()),
            h("td", null, upload.open_alert_count.toLocaleString()),
            h("td", null,
              h("span", {
                className: `status-pill ${upload.status === "completed" ? "success" : upload.status === "failed" ? "danger" : "neutral"}`,
              }, upload.status),
            ),
            h("td", null,
              h("button", {
                className: "button secondary",
                disabled: selectedUploadId === upload.id,
                onClick: () => onSelectUpload(upload.id),
              }, selectedUploadId === upload.id ? "Selected" : "View"),
            ),
          )),
          !uploads.length && h("tr", null, h("td", { colSpan: 11 }, "No CSV uploads yet.")),
        ),
      ),
    ),
  );
}
