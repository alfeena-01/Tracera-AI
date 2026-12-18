import { createElement } from "react";

const categoryClasses = new Set(["low", "medium", "high", "critical"]);

function formatScore(score) {
  if (!Number.isFinite(score)) return "Score unavailable";
  return `${Number.isInteger(score) ? score : score.toFixed(1)}/100`;
}

export default function TransactionAssessmentCell({ assessment }) {
  if (!assessment) {
    return createElement(
      "span",
      { className: "status-pill neutral" },
      "Not assessed",
    );
  }

  const category = assessment.risk_level?.toLowerCase();
  const categoryClass = categoryClasses.has(category) ? category : "neutral";
  const categoryLabel = categoryClasses.has(category) ? `${category} risk` : "Risk unavailable";
  const modelEstimate = assessment.model_classification === "fraud"
    ? "Likely fraudulent"
    : assessment.model_classification === "legitimate"
      ? "Likely legitimate"
      : "Estimate unavailable";

  return createElement(
    "div",
    { className: "transaction-assessment", "aria-label": "Saved risk assessment" },
    createElement(
      "span",
      {
        className: `status-pill ${assessment.model_classification === "fraud" ? "danger" : "neutral"}`,
      },
      modelEstimate,
    ),
    createElement(
      "span",
      { className: `status-pill ${categoryClass}` },
      categoryLabel,
    ),
    createElement(
      "span",
      { className: "transaction-risk-score" },
      formatScore(assessment.overall_risk_score),
    ),
  );
}
