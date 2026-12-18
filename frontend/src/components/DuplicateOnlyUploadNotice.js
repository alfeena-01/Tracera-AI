import { createElement } from "react";

export default function DuplicateOnlyUploadNotice({ upload, onSelectUpload }) {
  if (!upload || upload.status !== "duplicates_only") return null;

  const sourceUpload = upload.duplicate_of_upload;

  return createElement(
    "div",
    { className: "notice duplicate-only-notice", role: "status" },
    createElement(
      "p",
      null,
      createElement("strong", null, "No new transaction records were created."),
      ` All ${upload.rows_validated} CSV rows already exist in your account. This upload shows those existing transactions without copying their assessments or alerts.`,
    ),
    sourceUpload
      ? createElement(
          "button",
          {
            type: "button",
            className: "button secondary",
            onClick: () => onSelectUpload(sourceUpload.id),
          },
          `View original upload: ${sourceUpload.filename}`,
        )
      : createElement(
          "p",
          null,
          "The original upload could not be identified reliably, so no source upload is suggested.",
        ),
  );
}
