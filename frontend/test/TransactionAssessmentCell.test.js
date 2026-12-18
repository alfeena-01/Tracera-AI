import assert from "node:assert/strict";
import test from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

import TransactionAssessmentCell from "../src/components/TransactionAssessmentCell.js";

test("renders the saved model estimate, category, and score", () => {
  const markup = renderToStaticMarkup(createElement(TransactionAssessmentCell, {
    assessment: {
      model_classification: "fraud",
      risk_level: "high",
      overall_risk_score: 72,
    },
  }));

  assert.match(markup, /Likely fraudulent/);
  assert.match(markup, /high risk/);
  assert.match(markup, /72\/100/);
  assert.doesNotMatch(markup, /Not assessed/);
});

test("shows Not assessed only when no saved assessment exists", () => {
  const markup = renderToStaticMarkup(
    createElement(TransactionAssessmentCell, { assessment: null }),
  );

  assert.match(markup, /Not assessed/);
});

test("shows unavailable values rather than Not assessed for incomplete saved results", () => {
  const markup = renderToStaticMarkup(createElement(TransactionAssessmentCell, {
    assessment: {
      model_classification: "unknown",
      risk_level: "unknown",
      overall_risk_score: null,
    },
  }));

  assert.match(markup, /Estimate unavailable/);
  assert.match(markup, /Risk unavailable/);
  assert.match(markup, /Score unavailable/);
  assert.doesNotMatch(markup, /Not assessed/);
});
