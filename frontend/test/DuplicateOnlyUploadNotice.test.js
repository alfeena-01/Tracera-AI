import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import DuplicateOnlyUploadNotice from "../src/components/DuplicateOnlyUploadNotice.js";

test("explains duplicate-only uploads and navigates to a known source upload", () => {
  const selectedUploads = [];
  const element = DuplicateOnlyUploadNotice({
    upload: {
      status: "duplicates_only",
      duplicates_skipped: 4,
      duplicate_of_upload: { id: 12, filename: "original.csv" },
    },
    onSelectUpload: (uploadId) => selectedUploads.push(uploadId),
  });
  const markup = renderToStaticMarkup(element);
  const button = element.props.children.find((child) => child?.type === "button");

  assert.match(markup, /No new transactions were imported/);
  assert.match(markup, /All 4 rows already exist/);
  assert.match(markup, /original\.csv/);
  button.props.onClick();
  assert.deepEqual(selectedUploads, [12]);
});

test("explains when duplicate source provenance is unavailable without guessing", () => {
  const element = DuplicateOnlyUploadNotice({
    upload: {
      status: "duplicates_only",
      duplicates_skipped: 2,
      duplicate_of_upload: null,
    },
    onSelectUpload: () => assert.fail("Should not navigate without a known source."),
  });
  const markup = renderToStaticMarkup(element);

  assert.match(markup, /could not be identified reliably/);
  assert.doesNotMatch(markup, /<button/);
});

test("does not show duplicate-only messaging for normal uploads", () => {
  assert.equal(
    DuplicateOnlyUploadNotice({
      upload: { status: "uploaded", duplicates_skipped: 0 },
      onSelectUpload: () => {},
    }),
    null,
  );
});
