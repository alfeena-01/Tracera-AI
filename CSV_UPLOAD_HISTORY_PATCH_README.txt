TRACERA AI - CSV UPLOAD HISTORY PATCH

WHAT THIS PATCH ADDS
- Each new CSV upload gets its own DatasetUpload database record and upload ID.
- Each newly inserted CSV transaction is linked to that upload.
- Dashboard totals, fraud labels, high-risk counts, open alerts, risk distribution,
  and transaction activity are scoped to the selected CSV upload.
- Transaction Monitoring shows Past CSV Uploads with imported rows, total value,
  assessed rows, fraud rows, high-risk count, open alerts, and processing status.
- Selecting View on a history row switches the transaction table and dashboard
  to that upload.
- Batch analysis only processes the selected upload when an upload ID is supplied.
- Existing model/scoring logic is unchanged.

INSTALL
1. Stop the Tracera backend and frontend.
2. Make a backup copy of your current project folder and SQLite database.
3. Extract this ZIP into the Tracera_AI_Hackathon project root, preserving folders
   and allowing the files to be replaced.
4. Start the backend normally. On startup, the existing schema migration adds
   the upload ID column and creates the upload-history table.
5. Start the frontend normally and open Transaction Monitoring.

IMPORTANT LEGACY-DATA NOTE
The old database did not record which original CSV file created each transaction.
The migration therefore preserves all pre-existing CSV transactions in one history
entry named:
  Legacy imports (before upload history)
The original separate CSV boundaries cannot be reconstructed retroactively.
Every CSV uploaded after this patch will have its own independent history entry.

DUPLICATE TRANSACTION IDS
The existing transactions table has a globally unique transaction_id constraint.
If a later CSV contains transaction IDs already stored from an earlier upload,
those rows are still skipped as duplicates and counted in that upload's history.
This patch intentionally preserves the existing duplicate-handling behavior.

TEST RESULTS
- Full backend test suite: 133 passed.
- Frontend JSX/JavaScript syntax parsing: passed.
- A full Vite production build was not run because frontend npm dependencies were
  not installed in the isolated environment and the npm cache lacked a package.
  Run `npm install` (or `npm ci`) in frontend, then `npm run build`.

The fraud model, anomaly detector, risk formula, and alert thresholds are not changed.
