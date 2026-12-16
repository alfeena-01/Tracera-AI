import assert from "node:assert/strict";
import test from "node:test";

import { percentage } from "./format.js";

test("formats a decimal probability as a percentage once", () => {
  assert.equal(percentage(0.237), "23.7%");
});
