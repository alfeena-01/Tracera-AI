import { useEffect, useMemo, useState } from "react";

import { api } from "./services/api.js";
import TraceraChatbot from "./components/TraceraChatbot.jsx";
import traceraMark from "./assets/tracera-mark.jpeg";
import DuplicateOnlyUploadNotice from "./components/DuplicateOnlyUploadNotice.js";
import TransactionAssessmentCell from "./components/TransactionAssessmentCell.js";
import { percentage } from "./utils/format.js";

const navigationByRole = {
  admin: [
    { id: "dashboard", label: "Dashboard", mark: "OV" },
    { id: "transactions", label: "Transaction Monitoring", mark: "TX" },
    { id: "risk", label: "Risk Analysis", mark: "RA" },
    { id: "network", label: "Account Network", mark: "AN" },
    { id: "cases", label: "Investigation Cases", mark: "IC" },
    { id: "reports", label: "Investigation Reports", mark: "IR" },
    { id: "security", label: "Security Intelligence", mark: "SI" },
  ],
  analyst: [
    { id: "dashboard", label: "Dashboard", mark: "OV" },
    { id: "transactions", label: "Transaction Monitoring", mark: "TX" },
    { id: "risk", label: "Risk Analysis", mark: "RA" },
    { id: "network", label: "Account Network", mark: "AN" },
    { id: "cases", label: "Investigation Cases", mark: "IC" },
    { id: "security", label: "Security Intelligence", mark: "SI" },
  ],
  investigator: [
    { id: "dashboard", label: "Investigation Dashboard", mark: "OV" },
    { id: "transactions", label: "Transaction Review", mark: "TX" },
    { id: "network", label: "Account Network", mark: "AN" },
    { id: "cases", label: "Investigation Cases", mark: "IC" },
    { id: "reports", label: "Investigation Reports", mark: "IR" },
  ],
};

const currency = new Intl.NumberFormat(undefined, {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});
const amount = (value) => currency.format(value || 0);
const displayDate = (value) => value ? new Date(value).toLocaleString() : "—";

function PageTitle({ eyebrow, title, detail, action }) {
  return (
    <div className="page-title">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        {detail && <p className="muted">{detail}</p>}
      </div>
      {action}
    </div>
  );
}

function Message({ error, loading, children }) {
  if (loading) return <div className="message"><span className="spinner" /> Loading Tracera AI data…</div>;
  if (error) return <div className="message error-message" role="alert">{error}</div>;
  return children;
}

function AuthenticationPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "register") {
        await api.register({ email, full_name: fullName, password });
      }
      const response = await api.login({ email, password });
      sessionStorage.setItem("tracera_access_token", response.access_token);
      onAuthenticated(response.user);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="auth-screen">
      <form className="auth-card" onSubmit={submit}>
        <div className="auth-brand">
          <img src={traceraMark} alt="Tracera logo" />
          <div><strong>Tracera AI</strong><small>FINANCIAL INTELLIGENCE</small></div>
        </div>
        <h1>{mode === "login" ? "Secure sign in" : "Create analyst account"}</h1>
        <p className="muted">{mode === "register" ? "Public registration creates a Fraud Analyst account. Investigator access is administrator-provisioned." : "Access the transaction investigation workspace."}</p>
        {mode === "register" && (
          <label>
            Full name
            <input name="name" autoComplete="name" value={fullName} onChange={(event) => setFullName(event.target.value)} minLength={2} maxLength={160} required />
          </label>
        )}
        <label>
          Email
          <input name="email" type="email" autoComplete="email" autoCapitalize="none" spellCheck="false" value={email} onChange={(event) => setEmail(event.target.value)} required />
        </label>
        <label>
          Password
          <input name="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} minLength={mode === "register" ? 10 : 1} maxLength={128} required />
        </label>
        {error && <div className="message error-message" role="alert">{error}</div>}
        <button className="primary-button auth-submit" type="submit" disabled={submitting}>
          {submitting ? "Please wait…" : mode === "login" ? "Sign in" : "Register"}
        </button>
        <button
          className="auth-switch"
          type="button"
          onClick={() => { setError(""); setMode(mode === "login" ? "register" : "login"); }}
        >
          {mode === "login" ? "Create a new analyst account" : "Already have an account? Sign in"}
        </button>
        <p className="auth-note">Use authorized synthetic or test data only. Risk scores are decision support, not production-grade findings.</p>
      </form>
    </main>
  );
}

function StatCard({ label, value, caption, accent = "blue" }) {
  return (
    <article className={`stat-card accent-${accent}`}>
      <div className="stat-top"><span>{label}</span><span className="stat-dot" /></div>
      <strong>{value}</strong>
      <small>{caption}</small>
    </article>
  );
}

function ActivityChart({ data = [] }) {
  const width = 660;
  const height = 190;
  const max = Math.max(...data.map((point) => point.count), 1);
  const points = data.map((point, index) => {
    const x = data.length < 2 ? width / 2 : 16 + (index * (width - 32)) / (data.length - 1);
    const y = height - 20 - (point.count / max) * (height - 42);
    return `${x},${y}`;
  }).join(" ");
  return (
    <div className="chart-wrap">
      {data.length ? (
        <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Transaction activity by step">
          {[0, 1, 2, 3].map((line) => <line key={line} x1="0" x2={width} y1={25 + line * 43} y2={25 + line * 43} className="chart-grid" />)}
          <polyline points={points} fill="none" className="activity-line" />
          {data.map((point, index) => {
            const x = data.length < 2 ? width / 2 : 16 + (index * (width - 32)) / (data.length - 1);
            const y = height - 20 - (point.count / max) * (height - 42);
            return <circle key={`${point.step}-${index}`} cx={x} cy={y} r="3.5" className="activity-point"><title>{`Step ${point.step}: ${point.count} transactions`}</title></circle>;
          })}
        </svg>
      ) : <div className="chart-empty">Upload a dataset to see transaction activity.</div>}
      {data.length > 0 && <div className="chart-foot"><span>Earlier steps</span><span>Transaction steps</span><span>Latest steps</span></div>}
    </div>
  );
}

function RiskDistribution({ data = [] }) {
  const values = ["critical", "high", "medium", "low"].map((level) => ({
    level,
    count: data.find((item) => item.risk_level === level)?.count || 0,
  }));
  const maximum = Math.max(...values.map((item) => item.count), 1);
  return (
    <div className="distribution">
      {values.map((item) => (
        <div className="distribution-row" key={item.level}>
          <div className="distribution-label"><span className={`risk-dot ${item.level}`} />{item.level}<strong>{item.count}</strong></div>
          <div className="bar-track"><div className={`bar-fill ${item.level}`} style={{ width: `${(item.count / maximum) * 100}%` }} /></div>
        </div>
      ))}
      {!data.length && <p className="muted small">Run transaction analysis to populate risk distribution.</p>}
    </div>
  );
}

function DashboardPage({ user, selectedUploadId }) {
  const [metrics, setMetrics] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [liveTransactions, setLiveTransactions] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);
  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const [nextMetrics, nextAlerts, nextTransactions] = await Promise.all([
          api.dashboard(selectedUploadId),
          api.alerts(5, selectedUploadId),
          api.liveTransactions(5),
        ]);
        if (active) {
          setMetrics(nextMetrics);
          setAlerts(nextAlerts);
          setLiveTransactions(nextTransactions);
          setUpdatedAt(new Date());
          setError("");
        }
      } catch (reason) {
        if (active) setError(reason.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    refresh();
    const timer = window.setInterval(refresh, 5000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [refreshKey, selectedUploadId]);

  async function updateAlert(alertId, status) {
    try {
      await api.updateAlert(alertId, status);
      setRefreshKey((key) => key + 1);
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <section>
      <PageTitle eyebrow="OVERVIEW" title={`Welcome back, ${user?.full_name?.split(" ")[0] || "Analyst"}`} detail="Your intelligence workspace — live signals, emerging risk and investigations in one view."
        action={<button className="button secondary" onClick={() => setRefreshKey((key) => key + 1)}>Refresh now</button>} />
      <Message loading={loading} error={error}>
        {metrics && <>
          <p className="muted small live-updated">
            Showing {metrics.upload?.filename || "no CSV dataset selected"} · Auto-refreshes every 5 seconds
            {updatedAt ? ` · Updated ${displayDate(updatedAt)}` : ""}
          </p>
          <div className="stat-grid">
            <StatCard label="Total transactions" value={metrics.total_transactions.toLocaleString()} caption={`${amount(metrics.total_amount)} total value`} />
            <StatCard
              label="Fraud labels"
              value={metrics.fraud_labeled_transactions ? metrics.fraud_transactions.toLocaleString() : "Unavailable"}
              caption={metrics.fraud_labeled_transactions ? `${percentage(metrics.fraud_rate)} of ${metrics.fraud_labeled_transactions.toLocaleString()} labeled CSV rows` : "No isFraud ground-truth column in uploaded data"}
              accent="cyan"
            />
            <StatCard label="High-risk transactions" value={metrics.high_risk_transactions.toLocaleString()} caption="Model estimates requiring review" accent="orange" />
            <StatCard label="Open alerts" value={metrics.open_alerts.toLocaleString()} caption="Awaiting analyst attention" accent="red" />
          </div>
          <div className="panel-grid">
            <article className="panel wide-panel">
              <div className="panel-heading"><div><h2>Transaction activity</h2><p>Recorded activity by dataset step</p></div><span className="legend"><i /> Transactions</span></div>
              <ActivityChart data={metrics.activity} />
            </article>
            <article className="panel">
              <div className="panel-heading"><div><h2>Risk distribution</h2><p>Saved model risk assessments</p></div></div>
              <RiskDistribution data={metrics.risk_distribution} />
              <div className="demo-banner">PaySim-based estimates are illustrative, not production validated.</div>
            </article>
          </div>
          <div className="panel-grid dashboard-live-grid">
            <article className="panel">
              <div className="panel-heading"><div><h2>Recent live transactions</h2><p>External and simulator events · latest 5</p></div></div>
              <div className="feed-list">
                {liveTransactions.map((transaction) => {
                  const classification = transaction.risk_assessment?.model_classification;
                  return <div className="feed-item" key={transaction.id}>
                    <div className="feed-main"><strong className="mono">{transaction.transaction_id}</strong><span>{amount(transaction.amount)} · {transaction.transaction_type}</span></div>
                    <div className="feed-meta"><span>{transaction.source} · {displayDate(transaction.created_at)}</span><span className={`status-pill ${classification === "fraud" ? "danger" : "neutral"}`}>{classification === "fraud" ? "Likely fraudulent" : classification === "legitimate" ? "Likely legitimate" : transaction.risk_assessment ? "Unavailable" : "Not assessed"}</span></div>
                  </div>;
                })}
                {!liveTransactions.length && <div className="empty-state">No live external or simulator events yet.</div>}
              </div>
            </article>
            <article className="panel">
              <div className="panel-heading"><div><h2>Recent alerts</h2><p>High-risk assessments requiring analyst review</p></div></div>
              <div className="feed-list">
                {alerts.map((alert) => <div className="feed-item" key={alert.id}>
                  <div className="feed-main"><strong>{alert.title}</strong><span>{alert.transaction_ref} · {amount(alert.amount)}</span></div>
                  <p className="feed-explanation">{alert.explanation?.split("\n")[0] || "Risk assessment explanation unavailable."}</p>
                  <div className="feed-meta"><span>{alert.status} · {displayDate(alert.created_at)}</span>
                    {alert.status === "open" && <button className="button secondary small-button" onClick={() => updateAlert(alert.id, "acknowledged")}>Acknowledge</button>}
                    {alert.status === "acknowledged" && <button className="button secondary small-button" onClick={() => updateAlert(alert.id, "resolved")}>Resolve</button>}
                  </div>
                </div>)}
                {!alerts.length && <div className="empty-state">No alerts yet. High-risk assessments will appear here.</div>}
              </div>
            </article>
          </div>
        </>}
      </Message>
    </section>
  );
}

function TransactionsPage({ goToRisk, user, onTransactionSelected, selectedUploadId, onUploadSelected }) {
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState("");
  const [type, setType] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [fraudOnly, setFraudOnly] = useState("");
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [summary, setSummary] = useState(null);
  const [uploads, setUploads] = useState([]);
  const [duplicateUpload, setDuplicateUpload] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [uploading, setUploading] = useState(false);

  const loadRows = () => {
    setLoading(true);
    setError("");
    api.transactions({
      q: query,
      transaction_type: type,
      risk_level: riskLevel,
      fraud_only: fraudOnly === "true" ? true : fraudOnly === "false" ? false : undefined,
      upload_id: selectedUploadId,
      limit: 50,
    })
      .then(setRows).catch((reason) => setError(reason.message)).finally(() => setLoading(false));
    api.datasetSummary(selectedUploadId).then(setSummary).catch((reason) => setError(reason.message));
  };
  useEffect(() => { loadRows(); }, [query, type, riskLevel, fraudOnly, selectedUploadId]);
  useEffect(() => {
    api.datasetUploads().then(setUploads).catch((reason) => setError(reason.message));
  }, [selectedUploadId]);
  useEffect(() => {
    if (!selected) return;
    api.transaction(selected).then(setDetail).catch((reason) => setError(reason.message));
  }, [selected]);

  async function uploadFile(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setUploading(true);
    setError("");
    setNotice("");
    setDuplicateUpload(null);

    let uploadResult = null;
    let analyzed = 0;
    let pending = null;
    let analysisError = "";

    try {
      uploadResult = await api.uploadDataset(file);
      setDuplicateUpload(
        uploadResult.status === "duplicates_only"
          ? { ...uploadResult, id: uploadResult.upload_id }
          : null,
      );
      onUploadSelected?.(uploadResult.upload_id);

      setNotice(
        `${uploadResult.inserted.toLocaleString()} rows imported; ` +
        `${uploadResult.duplicates_skipped.toLocaleString()} duplicates skipped.`
      );

      if (uploadResult.inserted > 0) {
        let previousPending = null;
        while (true) {
          const batch = await api.analyzeBatch(500, uploadResult.upload_id);
          analyzed += batch.analyzed || 0;
          pending = batch.pending_after;

          setNotice(
            `${uploadResult.filename}: ${analyzed.toLocaleString()} assessed; ` +
            `${Number(pending).toLocaleString()} remaining in this upload.`
          );

          if (pending === 0) break;
          if (
            !batch.analyzed ||
            (previousPending !== null && pending >= previousPending)
          ) {
            analysisError = "Analysis stopped because the pending count did not decrease.";
            break;
          }
          previousPending = pending;
        }
      }

      if (pending === 0 || pending === null) {
        setNotice(
          `${uploadResult.filename}: ${uploadResult.inserted.toLocaleString()} imported, ` +
          `${analyzed.toLocaleString()} assessed, ` +
          `${uploadResult.duplicates_skipped.toLocaleString()} duplicates skipped.`
        );
      } else if (!analysisError) {
        analysisError = `${pending.toLocaleString()} transactions remain pending in this upload.`;
      }
    } catch (reason) {
      analysisError = typeof reason.message === "string" ? reason.message : "Dataset processing failed.";
    } finally {
      try {
        const nextUploads = await api.datasetUploads();
        setUploads(nextUploads);
      } catch (refreshError) {
        setError(refreshError.message);
      }
      setUploading(false);
    }

    if (analysisError) {
      setError(
        `Upload ${uploadResult ? "saved" : "failed"}. Analysis status: ${analysisError}`
      );
    }
  }

  function closeTransactionDetail() {
    setSelected(null);
    setDetail(null);
    onTransactionSelected?.(null);
  }

  const selectedUpload = uploads.find((upload) => upload.id === selectedUploadId)
    || (duplicateUpload?.id === selectedUploadId ? duplicateUpload : null);

  return (
    <section>
      <PageTitle eyebrow="MONITORING" title={user?.role === "investigator" ? "Transaction review" : "Transaction monitoring"} detail={user?.role === "investigator" ? "Review imported transactions, risk assessments, and evidence." : "Search, review, and import PaySim-compatible transaction data."}
        action={["admin", "analyst"].includes(user?.role) ? <label className={`button primary upload-button ${uploading ? "disabled" : ""}`}>{uploading ? "Uploading…" : "Upload CSV"}<input type="file" accept=".csv,text/csv" disabled={uploading} onChange={uploadFile} /></label> : null} />
      {summary && <div className="summary-strip"><span><strong>{summary.total_transactions.toLocaleString()}</strong> records in selected CSV</span><span><strong>{amount(summary.total_amount)}</strong> total amount</span><span><strong>{summary.fraud_transactions.toLocaleString()}</strong> fraud labels</span></div>}
      {notice && <div className="notice" role="status">{notice}</div>}
      <DuplicateOnlyUploadNotice
        upload={selectedUpload}
        onSelectUpload={(uploadId) => onUploadSelected?.(uploadId)}
      />
      {error && <div className="message error-message" role="alert">{error}</div>}
      <article className="panel table-panel">
        <div className="panel-heading">
          <div><h2>Past CSV uploads</h2><p>Select an upload to view only its transactions and results.</p></div>
        </div>
        <div className="table-scroll">
          <table>
            <thead><tr><th>CSV file</th><th>Uploaded</th><th>Imported</th><th>Total value</th><th>Assessed</th><th>Fraud</th><th>High risk</th><th>Open alerts</th><th>Status</th><th /></tr></thead>
            <tbody>
              {uploads.map((upload) => (
                <tr key={upload.id}>
                  <td className="mono">{upload.filename}</td>
                  <td>{displayDate(upload.uploaded_at)}</td>
                  <td>{upload.inserted.toLocaleString()}</td>
                  <td>{amount(upload.total_amount)}</td>
                  <td>{upload.assessed_count.toLocaleString()} / {upload.inserted.toLocaleString()}</td>
                  <td>{upload.fraud_labels.toLocaleString()}</td>
                  <td>{upload.high_risk_count.toLocaleString()}</td>
                  <td>{upload.open_alert_count.toLocaleString()}</td>
                  <td><span className={`status-pill ${upload.status === "completed" ? "success" : upload.status === "failed" ? "danger" : "neutral"}`}>{upload.status}</span></td>
                  <td>
                    <button
                      className="button secondary"
                      disabled={selectedUploadId === upload.id}
                      onClick={() => onUploadSelected?.(upload.id)}
                    >
                      {selectedUploadId === upload.id ? "Selected" : "View"}
                    </button>
                  </td>
                </tr>
              ))}
              {!uploads.length && <tr><td colSpan="10">No CSV uploads yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </article>
      <div className="panel table-panel">
        <div className="filters">
          <label className="search-field"><span>Search</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Transaction or account ID" /></label>
          <label className="select-field"><span>Type</span><select value={type} onChange={(event) => setType(event.target.value)}><option value="">All types</option><option>TRANSFER</option><option>CASH_OUT</option><option>PAYMENT</option><option>CASH_IN</option><option>DEBIT</option></select></label>
          <label className="select-field"><span>Risk</span><select value={riskLevel} onChange={(event) => setRiskLevel(event.target.value)}><option value="">All risk levels</option><option value="critical">Critical risk</option><option value="high">High risk</option><option value="medium">Medium risk</option><option value="low">Low risk</option></select></label>
          <label className="select-field"><span>Ground-truth label</span><select value={fraudOnly} onChange={(event) => setFraudOnly(event.target.value)}><option value="">All labels</option><option value="true">Fraud only</option><option value="false">Legitimate only</option></select></label>
          <span className="row-count">{rows.length} shown · up to 50</span>
        </div>
        <Message loading={loading}>
          <div className="table-scroll"><table><thead><tr><th>Transaction</th><th>Type</th><th>Amount</th><th>Sender</th><th>Receiver</th><th>Ground truth</th><th>Model estimate</th><th /></tr></thead>
            <tbody>{rows.map((row) => <tr key={row.id} onClick={() => { setSelected(row.id); onTransactionSelected?.(row.transaction_id); }} className="clickable-row">
              <td className="mono">{row.transaction_id}</td><td><span className="type-pill">{row.transaction_type}</span></td><td>{amount(row.amount)}</td>
              <td className="mono truncate">{row.name_orig || "—"}</td><td className="mono truncate">{row.name_dest || "—"}</td>
              <td><span className={`status-pill ${row.label_known && row.is_fraud ? "danger" : "neutral"}`}>{row.label_known ? row.is_fraud ? "Fraud" : "Legitimate" : "Unknown"}</span></td>
              <td><TransactionAssessmentCell assessment={row.risk_assessment} /></td><td className="arrow">›</td>
            </tr>)}</tbody>
          </table></div>
          {!rows.length && <div className="empty-state">No transactions found. Upload a CSV to get started.</div>}
        </Message>
      </div>
      {selected && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeTransactionDetail(); }}>
        <article className="modal panel">
          <div className="modal-head"><div><p className="eyebrow">TRANSACTION DETAIL</p><h2>{detail?.transaction_id || "Loading…"}</h2></div><button className="icon-button" onClick={closeTransactionDetail} aria-label="Close details">×</button></div>
          {detail && <>
            <div className="detail-grid"><div><small>Type</small><strong>{detail.transaction_type}</strong></div><div><small>Amount</small><strong>{amount(detail.amount)}</strong></div><div><small>Sender</small><strong className="mono">{detail.name_orig || "—"}</strong></div><div><small>Receiver</small><strong className="mono">{detail.name_dest || "—"}</strong></div><div><small>Ground-truth label</small><strong>{detail.label_known ? detail.is_fraud ? "Fraud" : "Legitimate" : "Unknown"}</strong></div><div><small>Recorded</small><strong>{displayDate(detail.created_at)}</strong></div></div>
            {detail.risk_assessment && <div className="inline-risk">Model estimate: <strong>{detail.risk_assessment.model_classification === "fraud" ? "Likely fraudulent" : detail.risk_assessment.model_classification === "legitimate" ? "Likely legitimate" : "Unavailable"}</strong> · {percentage(detail.risk_assessment.fraud_probability)} fraud probability · {detail.risk_assessment.risk_level} risk</div>}
            <div className="modal-actions"><button className="button primary" onClick={() => goToRisk(selected)}>Open risk analysis</button><button className="button secondary" onClick={closeTransactionDetail}>Close</button></div>
          </>}
        </article>
      </div>}
    </section>
  );
}

function RiskPage({ initialTransaction, onTransactionSelected }) {
  const [rows, setRows] = useState([]);
  const [selected, setSelected] = useState("");
  const [risk, setRisk] = useState(null);
  const [batchResult, setBatchResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    api.transactions({ limit: 100 }).then((result) => {
      setRows(result);
      if (result.length) {
        const selectedId = String(initialTransaction || result[0].id);
        setSelected(selectedId);
        onTransactionSelected?.(
          result.find((row) => String(row.id) === selectedId)?.transaction_id || null
        );
      } else {
        setSelected("");
        onTransactionSelected?.(null);
      }
    }).catch((reason) => setError(reason.message)).finally(() => setLoading(false));
  }, [initialTransaction, onTransactionSelected]);
  async function analyze() {
    if (!selected) return;
    setAnalyzing(true);
    setError("");
    try {
      setRisk(await api.analyze(selected));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setAnalyzing(false);
    }
  }
  async function analyzeBatch() {
    setAnalyzing(true);
    setError("");
    setBatchResult(null);
    try {
      let analyzed = 0;
      let last;
      do {
        last = await api.analyzeBatch(500);
        analyzed += last.analyzed || 0;
        setBatchResult({ analyzed, pending_after: last.pending_after });
      } while (last.analyzed === 500);
      setRows(await api.transactions({ limit: 100 }));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setAnalyzing(false);
    }
  }
  return (
    <section>
      <PageTitle eyebrow="DECISION SUPPORT" title="Risk analysis" detail="Inspect risk signals and recommended review actions for a transaction." />
      <div className="demo-banner prominent">Trained and evaluated on synthetic PaySim data. Estimates are illustrative and are not production validated.</div>
      <div className="panel analysis-picker"><label className="select-field"><span>Transaction</span><select value={selected} onChange={(event) => { const selectedId = event.target.value; setSelected(selectedId); setRisk(null); onTransactionSelected?.(rows.find((row) => String(row.id) === selectedId)?.transaction_id || null); }}><option value="">Choose transaction</option>{rows.map((row) => <option key={row.id} value={row.id}>{row.transaction_id} · {row.transaction_type} · {amount(row.amount)}</option>)}</select></label><button className="button primary" onClick={analyze} disabled={!selected || analyzing}>{analyzing ? "Analyzing…" : "Run model analysis"}</button><button className="button" onClick={analyzeBatch} disabled={analyzing}>{analyzing ? "Analyzing…" : "Analyze pending CSV records"}</button></div>
      {batchResult && <div className="message">Analyzed {batchResult.analyzed} pending historical CSV transaction(s). Model results remain separate from known CSV labels.</div>}
      {loading && <div className="message"><span className="spinner" /> Loading transactions…</div>}
      {error && <div className="message error-message" role="alert">{error}</div>}
      {!loading && !rows.length && <div className="empty-state panel">Upload transactions before running risk analysis.</div>}
      {risk && <div className="panel risk-result">
        <div className="risk-score-head"><div><p className="eyebrow">OVERALL RISK SCORE</p><div className={`score-value ${risk.risk_level}`}>{risk.overall_risk_score}<span>/100</span></div></div><span className={`status-pill ${risk.risk_level}`}>{risk.risk_level} risk</span></div>
        <div className="inline-risk">Model classification: <strong>{risk.model_classification === "fraud" ? "Likely fraudulent" : risk.model_classification === "legitimate" ? "Likely legitimate" : "Unavailable"}</strong> · Decision threshold: {percentage(risk.classification_threshold)}</div>
        <div className="score-grid">
          <ScoreBar label="Calibrated fraud probability" value={risk.fraud_probability * 100} display={percentage(risk.fraud_probability)} />
        </div>
        <div className="explanation-box"><h3>Risk explanation</h3><p>{risk.explanation}</p><p className="muted small">Overall score combines available signals; unavailable components are excluded: {risk.unavailable_components.join(", ") || "none"}.</p><h3>Independent anomaly signal</h3><p>{risk.anomaly_status === "available" ? `Threshold decision: ${risk.anomaly_detected ? "anomaly detected" : "not detected"}. Anomaly score: ${(risk.anomaly_score * 100).toFixed(1)}% (higher means more unusual). ${risk.anomaly_reason}` : risk.anomaly_reason}</p><h3>Sender behavior</h3><p>{risk.behavior_findings.length ? risk.behavior_findings.join(" ") : risk.behavior_status === "available" ? "No sender amount deviation met the documented 5x-median review threshold." : "Insufficient sender history for a behavioral comparison; this is not itself a risk signal."}</p><h3>Recommended action</h3><p>{risk.recommended_action}</p></div>
        <small className="model-footnote">Analysis source: {risk.model_version} · {displayDate(risk.assessed_at)}</small>
      </div>}
    </section>
  );
}

function ScoreBar({ label, value, display }) {
  return <div className="score-bar"><div><span>{label}</span><strong>{display}</strong></div><div className="bar-track"><div className="bar-fill blue" style={{ width: `${Math.min(value, 100)}%` }} /></div></div>;
}

function NetworkPage() {
  const [accountId, setAccountId] = useState("");
  const [depth, setDepth] = useState("1");
  const [graph, setGraph] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  async function search(event) {
    event.preventDefault();
    const normalizedAccountId = accountId.trim();
    if (!normalizedAccountId) {
      setError("Enter an account ID before analyzing the network.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      setGraph(await api.network(normalizedAccountId, Number(depth)));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setLoading(false);
    }
  }
  const nodes = graph?.connected_accounts || [];
  const center = { x: 250, y: 170 };
  const positions = useMemo(() => nodes.map((node, index) => {
    const angle = (2 * Math.PI * index) / Math.max(nodes.length, 1) - Math.PI / 2;
    return { ...node, x: center.x + 150 * Math.cos(angle), y: center.y + 110 * Math.sin(angle) };
  }), [nodes]);
  const positionMap = useMemo(() => Object.fromEntries([
    [graph?.account_id, center],
    ...positions.map(node => [node.account_id, node]),
  ]), [graph?.account_id, positions]);
  return (
    <section>
      <PageTitle eyebrow="RELATIONSHIP INTELLIGENCE" title="Account network" detail="Explore sender and receiver links across uploaded transactions." />
      <form className="panel network-search" onSubmit={search}>
        <label className="search-field network-account-field">
          <span>Account ID</span>
          <input
            required
            value={accountId}
            onChange={(event) => {
              setAccountId(event.target.value);
              setError("");
            }}
            placeholder="For example, an account from your dataset"
          />
        </label>
        <label className="select-field network-depth-field">
          <span>Relationship depth</span>
          <span className="select-control-wrap">
            <select className="select-control" value={depth} onChange={(event) => setDepth(event.target.value)}>
              <option value="1">Direct connections</option>
              <option value="2">2-hop network</option>
              <option value="3">3-hop network</option>
            </select>
          </span>
        </label>
        <button className="button primary" disabled={loading || !accountId.trim()}>
          {loading ? "Searching…" : "Analyze network"}
        </button>
      </form>
      {error && <div className="message error-message" role="alert">{error}</div>}
      {graph && <>
        <div className="stat-grid network-stats"><StatCard label="Connected transactions" value={graph.transaction_count} caption={`${graph.depth}-hop transaction paths`} /><StatCard label="Connected accounts" value={nodes.length} caption="Distinct counterparties" accent="cyan" /><StatCard label="Suspicious connections" value={graph.suspicious_connections} caption="Fraud label or high demo score" accent="orange" /></div>
        <div className="panel network-panel"><div className="panel-heading"><div><h2>Network visualization</h2><p>{graph.truncated ? "Showing a capped sample of recent transactions." : `Network paths up to ${graph.depth} hop(s) from the dataset.`}</p></div></div>
          {nodes.length ? <svg className="network-svg" viewBox="0 0 500 340" role="img" aria-label={`Account network centered on ${graph.account_id}`}>
            {graph.edges.map((edge) => {
              const from = positionMap[edge.from];
              const to = positionMap[edge.to];
              if (!from || !to) return null;
              return <line key={`${edge.transaction_id}-${edge.from}-${edge.to}`} x1={from.x} y1={from.y} x2={to.x} y2={to.y} className={edge.suspicious ? "network-edge suspicious" : "network-edge"}><title>{`${edge.transaction_id} · ${amount(edge.amount)} · ${edge.suspicious ? "Flagged for review" : "No high-risk flag"}`}</title></line>;
            })}
            <circle cx={center.x} cy={center.y} r="36" className="network-node central" /><text x={center.x} y={center.y + 4} className="network-label center-label">{graph.account_id.slice(0, 12)}</text>
            {positions.map((node) => <g key={node.account_id}><circle cx={node.x} cy={node.y} r="25" className="network-node" /><text x={node.x} y={node.y + 4} className="network-label">{node.account_id.slice(0, 9)}</text></g>)}
          </svg> : <div className="empty-state">No connected accounts found for this ID.</div>}
          <p className="muted small">{graph.disclaimer}</p><div className="connection-list">{nodes.slice(0, 8).map((node) => <div key={node.account_id}><span className="risk-dot blue-dot" /><span className="mono">{node.account_id}</span><small>{node.transaction_count} tx · {amount(node.total_amount)}</small></div>)}</div>
        </div>
      </>}
    </section>
  );
}

function CasesPage({ user }) {
  const [cases, setCases] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [form, setForm] = useState({ title: "", description: "", transaction_id: "", priority: "medium" });
  const [notes, setNotes] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);
  const reload = () => api.cases().then(setCases).catch((reason) => setError(reason.message)).finally(() => setLoading(false));
  useEffect(() => {
    reload();
    api.transactions({ limit: 100 }).then(setTransactions).catch((reason) => setError(reason.message));
  }, []);
  async function create(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await api.createCase({ ...form, transaction_id: form.transaction_id ? Number(form.transaction_id) : null });
      setForm({ title: "", description: "", transaction_id: "", priority: "medium" });
      setNotice("Investigation case created.");
      reload();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setSaving(false);
    }
  }
  async function changeStatus(id, status) {
    try {
      await api.updateCase(id, { status });
      reload();
    } catch (reason) { setError(reason.message); }
  }
  async function addNote(id) {
    if (!notes[id]?.trim()) return;
    try {
      await api.addCaseNote(id, notes[id].trim());
      setNotes({ ...notes, [id]: "" });
      setNotice("Investigation note added.");
      reload();
    } catch (reason) { setError(reason.message); }
  }
  return (
    <section>
      <PageTitle eyebrow="CASE MANAGEMENT" title="Investigation cases" detail="Create a case, track its status, and keep an auditable note trail." />
      {["admin", "analyst"].includes(user?.role) && <form className="panel create-form" onSubmit={create}><div className="form-heading"><h2>New investigation</h2><span className="muted small">Required fields are marked</span></div>
        <div className="form-grid"><label>Case title *<input required minLength="3" maxLength="255" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="Describe the investigation" /></label>
          <label>Priority<span className="select-control-wrap"><select className="select-control" value={form.priority} onChange={(event) => setForm({ ...form, priority: event.target.value })}><option>low</option><option>medium</option><option>high</option><option>critical</option></select></span></label>
          <label>Linked transaction<span className="select-control-wrap"><select className="select-control" value={form.transaction_id} onChange={(event) => setForm({ ...form, transaction_id: event.target.value })}><option value="">No linked transaction</option>{transactions.map((tx) => <option key={tx.id} value={tx.id}>{tx.transaction_id} · {amount(tx.amount)}</option>)}</select></span></label>
          <label className="span-two">Description<textarea rows="2" maxLength="10000" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Initial context and reason for review" /></label>
        </div><button className="button primary" disabled={saving}>{saving ? "Creating…" : "Create case"}</button>
      </form>}
      {error && <div className="message error-message" role="alert">{error}</div>}{notice && <div className="notice">{notice}</div>}
      <div className="case-list"><Message loading={loading}>
        {cases.map((item) => <article className="panel case-card" key={item.id}>
          <div className="case-main"><div><span className="case-number">{item.case_number}</span><h3>{item.title}</h3><p>{item.description || "No description provided."}</p></div><div className="case-controls"><span className={`status-pill ${item.priority}`}>{item.priority} priority</span><span className="select-control-wrap case-status-select"><select className="select-control" value={item.status} onChange={(event) => changeStatus(item.id, event.target.value)} aria-label={`Status for ${item.case_number}`}><option value="open">Open</option><option value="in_progress">In progress</option><option value="closed">Closed</option></select></span></div></div>
          <div className="case-meta">Created {displayDate(item.created_at)}{item.transaction_id && <span> · Transaction #{item.transaction_id}</span>}</div>
          {item.notes && <div className="notes-preview"><strong>Notes</strong><p>{item.notes}</p></div>}
          <div className="note-entry"><input value={notes[item.id] || ""} onChange={(event) => setNotes({ ...notes, [item.id]: event.target.value })} placeholder="Add an investigation note" maxLength="5000" /><button className="button secondary" onClick={() => addNote(item.id)} disabled={!notes[item.id]?.trim()}>Add note</button></div>
        </article>)}
        {!cases.length && <div className="empty-state panel">No investigation cases yet. Create one above.</div>}
      </Message></div>
    </section>
  );
}

function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [cases, setCases] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({ title: "", case_id: "", transaction_id: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const reload = () => api.reports().then((items) => { setReports(items); if (!selected && items.length) setSelected(items[0]); }).catch((reason) => setError(reason.message)).finally(() => setLoading(false));
  useEffect(() => {
    reload();
    api.cases().then(setCases).catch((reason) => setError(reason.message));
    api.transactions({ limit: 100 }).then(setTransactions).catch((reason) => setError(reason.message));
  }, []);
  async function generate(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const report = await api.createReport({
        title: form.title,
        case_id: form.case_id ? Number(form.case_id) : null,
        transaction_id: form.transaction_id ? Number(form.transaction_id) : null,
      });
      setForm({ title: "", case_id: "", transaction_id: "" });
      setSelected(report);
      reload();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setSaving(false);
    }
  }
  return (
    <section className="reports-page">
      <PageTitle eyebrow="DOCUMENTATION" title="Investigation reports" detail="Generate and review a case summary for internal investigation records." action={<button className="button secondary" onClick={() => window.print()} disabled={!selected}>Print / export</button>} />
      <form className="panel report-form" onSubmit={generate}><h2>Generate report</h2><div className="form-grid">
        <label>Report title *<input required minLength="3" maxLength="255" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="Investigation summary" /></label>
        <label>Case<select value={form.case_id} onChange={(event) => setForm({ ...form, case_id: event.target.value })}><option value="">No case</option>{cases.map((item) => <option key={item.id} value={item.id}>{item.case_number} · {item.title}</option>)}</select></label>
        <label className="span-two">Transaction<select value={form.transaction_id} onChange={(event) => setForm({ ...form, transaction_id: event.target.value })}><option value="">No transaction</option>{transactions.map((item) => <option key={item.id} value={item.id}>{item.transaction_id} · {amount(item.amount)}</option>)}</select></label>
      </div><button className="button primary" disabled={saving}>{saving ? "Generating…" : "Generate report"}</button></form>
      {error && <div className="message error-message" role="alert">{error}</div>}
      <div className="report-layout"><div className="panel report-list"><div className="panel-heading"><div><h2>Saved reports</h2><p>Stored in the investigation database</p></div></div>
        <Message loading={loading}>{reports.map((report) => <button key={report.id} className={`report-item ${selected?.id === report.id ? "selected" : ""}`} onClick={() => setSelected(report)}><strong>{report.title}</strong><small>{displayDate(report.created_at)}</small></button>)}{!reports.length && <div className="empty-state">No reports generated yet.</div>}</Message>
      </div>
      <article className="panel report-detail" id="report-content">{selected ? <><div className="report-detail-head"><div><p className="eyebrow">INVESTIGATION REPORT</p><h2>{selected.title}</h2><p className="muted">Generated {displayDate(selected.created_at)}</p></div><span className="report-id">SP-R{String(selected.id).padStart(5, "0")}</span></div><pre>{selected.content}</pre></> : <div className="empty-state">Select or generate a report to view details.</div>}</article></div>
    </section>
  );
}


function SecurityIntelligencePage() {
  const [eventType, setEventType] = useState("login");
  const [form, setForm] = useState({
    account_id: "",
    url: "",
    failed_login_attempts: "",
    password_reset_attempts: "",
    new_device: false,
    unusual_time: false,
    unusual_location: false,
    profile_changed: false,
    device_type: "",
    os: "",
    browser: "",
    screen_resolution: "",
    amount: "",
    merchant: "",
    related_transaction_ref: "",
  });

  const [history, setHistory] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;

    api.securityEvents({ limit: 50 })
      .then((data) => {
        if (active) setHistory(data.events || []);
      })
      .catch((err) => {
        if (active) setError(err.message || "Could not load security events.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  function updateField(name, value) {
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      const payload = {
        client_event_id:
          globalThis.crypto?.randomUUID?.() ||
          `security-${Date.now()}-${Math.random().toString(36).slice(2)}`,
        event_type: eventType,
      };

      if (form.account_id.trim()) {
        payload.account_id = form.account_id.trim();
      }

      if (eventType === "login") {
        if (form.failed_login_attempts !== "") {
          payload.failed_login_attempts = Number(form.failed_login_attempts);
        }
        if (form.password_reset_attempts !== "") {
          payload.password_reset_attempts = Number(form.password_reset_attempts);
        }

        if (form.new_device) payload.new_device = true;
        if (form.unusual_time) payload.unusual_time = true;
        if (form.unusual_location) payload.unusual_location = true;
        if (form.profile_changed) payload.profile_changed = true;
      }

      if (eventType === "url_check") {
        payload.url = form.url.trim();
      }

      if (eventType === "device_change") {
        payload.device = {
          device_type: form.device_type.trim(),
          os: form.os.trim(),
          browser: form.browser.trim(),
          screen_resolution: form.screen_resolution.trim(),
        };
        if (form.new_device) payload.new_device = true;
      }

      if (eventType === "transaction_security") {
        payload.amount = Number(form.amount);
        payload.merchant = form.merchant.trim();

        if (form.related_transaction_ref.trim()) {
          payload.related_transaction_ref =
            form.related_transaction_ref.trim();
        }
      }

      const result = await api.createSecurityEvent(payload);
      setSelected(result);
      setSuccess("Security event submitted and assessed successfully.");

      const latest = await api.securityEvents({ limit: 50 });
      setHistory(latest.events || []);
    } catch (err) {
      setError(err.message || "Could not submit the security event.");
    } finally {
      setSubmitting(false);
    }
  }

  const assessment = selected?.assessment;
  const event = selected?.event;

  function textField(label, name, placeholder, required = false, type = "text", wide = false) {
    return (
      <label className={`security-field ${wide ? "security-field-wide" : ""}`} key={name}>
        <span>{label}{required && <b>Required</b>}</span>
        <input
          id={`security-${name}`}
          className="security-control"
          type={type}
          value={form[name]}
          placeholder={placeholder}
          required={required}
          min={type === "number" ? "0" : undefined}
          step={type === "number" ? "any" : undefined}
          onChange={(e) => updateField(name, e.target.value)}
        />
      </label>
    );
  }

  function checkField(label, name) {
    return (
      <label className="security-check" key={name}>
        <input
          type="checkbox"
          checked={form[name]}
          onChange={(e) => updateField(name, e.target.checked)}
        />
        <span>{label}</span>
      </label>
    );
  }

  function formatDate(value) {
    if (!value) return "Date unavailable";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  }

  return (
    <section className="security-page">
      <PageTitle
        eyebrow="SECURITY"
        title="Security Intelligence"
        detail="Submit security events, review detector evidence, and inspect risk assessments."
      />

      {error && (
        <div className="message error-message" role="alert">{error}</div>
      )}
      {success && (
        <div className="notice security-success" role="status">{success}</div>
      )}

      <section className="panel security-form">
        <div className="panel-heading security-panel-heading">
          <div>
            <h2>Submit a security event</h2>
            <p>Choose an event type and add the signals available for review.</p>
          </div>
          <span className="security-step">EVENT INTAKE</span>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="security-grid security-context-grid">
            <label className="security-field" htmlFor="security-event-type">
              <span>Event type</span>
              <span className="security-select-wrap">
                <select
                  id="security-event-type"
                  className="security-control security-select"
                  value={eventType}
                  onChange={(e) => {
                    setEventType(e.target.value);
                    setError("");
                    setSuccess("");
                  }}
                >
                  <option value="login">Login security</option>
                  <option value="url_check">Phishing URL check</option>
                  <option value="device_change">Device change</option>
                  <option value="transaction_security">Transaction security</option>
                </select>
              </span>
            </label>
            {textField("Account ID", "account_id", "Example: ACC-1001")}
          </div>

          {eventType === "login" && (
            <>
              <div className="security-section-heading">
                <h3>Authentication signals</h3>
                <p>Record the activity that prompted this security review.</p>
              </div>
              <div className="security-grid">
                {textField(
                  "Failed login attempts",
                  "failed_login_attempts",
                  "e.g. 5",
                  false,
                  "number"
                )}
                {textField(
                  "Password reset attempts",
                  "password_reset_attempts",
                  "e.g. 2",
                  false,
                  "number"
                )}
              </div>
              <div className="security-checks">
                {checkField("New device detected", "new_device")}
                {checkField("Unusual login time", "unusual_time")}
                {checkField("Unusual location", "unusual_location")}
                {checkField("Profile details changed", "profile_changed")}
              </div>
              <p className="security-hint">
                Provide at least one authentication signal for a meaningful
                assessment.
              </p>
            </>
          )}

          {eventType === "url_check" && (
            <>
              <div className="security-section-heading">
                <h3>URL analysis</h3>
                <p>Inspect a URL using the available rule-based signals.</p>
              </div>
              <div className="security-grid">
                {textField("URL to inspect", "url", "https://example.com", true, "text", true)}
              </div>
              <p className="security-hint">
                This uses rule-based URL heuristics, not a live threat
                intelligence database.
              </p>
            </>
          )}

          {eventType === "device_change" && (
            <>
              <div className="security-section-heading">
                <h3>Device information</h3>
                <p>Capture the device details associated with the event.</p>
              </div>
              <div className="security-grid">
                {textField("Device type", "device_type", "e.g. Mobile", true)}
                {textField("Operating system", "os", "e.g. Android 15", true)}
                {textField("Browser", "browser", "e.g. Chrome", true)}
                {textField(
                  "Screen resolution",
                  "screen_resolution",
                  "e.g. 1080x2400",
                  true
                )}
              </div>
              <div className="security-checks security-checks-single">
                {checkField("This is a new device", "new_device")}
              </div>
              <p className="security-hint">
                Device comparison needs a previous device baseline, unless
                you explicitly mark this as a new device.
              </p>
            </>
          )}

          {eventType === "transaction_security" && (
            <>
              <div className="security-section-heading">
                <h3>Transaction information</h3>
                <p>Provide transaction details to check available patterns.</p>
              </div>
              <div className="security-grid">
                {textField("Amount", "amount", "e.g. 2500", true, "number")}
                {textField("Merchant", "merchant", "e.g. Store ABC", true)}
                {textField(
                  "Related transaction reference",
                  "related_transaction_ref",
                  "Optional transaction ID",
                  false,
                  "text",
                  true
                )}
              </div>
              <p className="security-hint">
                Transaction pattern analysis improves when previous events
                for the same account have been recorded.
              </p>
            </>
          )}

          <div className="security-form-footer">
            <p>Only submit information you are authorized to review.</p>
            <button className="button primary" type="submit" disabled={submitting}>
              {submitting ? "Assessing..." : "Submit and assess event"}
            </button>
          </div>
        </form>
      </section>

      {selected && assessment && (
        <section className="panel security-result-panel">
          <div className="panel-heading security-panel-heading">
            <div>
              <h2>Assessment result</h2>
              <p>Detector output and recommended action for this event.</p>
            </div>
            <span className="security-step">ASSESSMENT</span>
          </div>

          <div className="security-result-body">
            <div className="stat-grid security-stat-grid">
              <StatCard
                label="Risk score"
                value={assessment.overall_score == null ? "Unavailable" : `${assessment.overall_score}/100`}
                caption="Combined security assessment"
                accent="orange"
              />
              <StatCard
                label="Risk level"
                value={assessment.risk_level || "Unknown"}
                caption="Based on available detector signals"
                accent="red"
              />
              <StatCard
                label="Assessment status"
                value={assessment.assessment_status || "Unavailable"}
                caption="Event processing result"
                accent="cyan"
              />
            </div>

            <div className="security-result-summary">
              <div>
                <span>Event</span>
                <strong>{event?.event_type || "Unknown"}{event?.account_id && ` · Account ${event.account_id}`}</strong>
              </div>
              <div>
                <span>Recommended action</span>
                <strong>{assessment.recommended_action || "Not provided"}</strong>
              </div>
            </div>

            <div className="security-result-grid">
              <article className="security-data-card">
                <div className="security-data-heading"><h3>Coverage</h3><span>DETECTOR AVAILABILITY</span></div>
                <pre className="security-json">{JSON.stringify(assessment.coverage || {}, null, 2)}</pre>
              </article>
              <article className="security-data-card">
                <div className="security-data-heading"><h3>Detector results</h3><span>ANALYSIS OUTPUT</span></div>
                <pre className="security-json">{JSON.stringify(assessment.detector_results || {}, null, 2)}</pre>
              </article>
              <article className="security-data-card security-evidence-card">
                <div className="security-data-heading"><h3>Evidence</h3><span>{assessment.evidence?.length || 0} ITEMS</span></div>
                {assessment.evidence?.length ? (
                  <ul className="security-evidence-list">
                    {assessment.evidence.map((item, index) => (
                      <li key={index}>{typeof item === "string" ? item : JSON.stringify(item)}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="security-empty-evidence">No evidence was returned by the available detectors.</p>
                )}
              </article>
            </div>
            <p className="security-engine-note">
              Engine: {assessment.engine_version || "Unknown"} · Assessed: {formatDate(assessment.assessed_at)}
            </p>
          </div>
        </section>
      )}

      <section className="panel security-history">
        <div className="panel-heading security-panel-heading">
          <div>
            <h2>Security event history</h2>
            <p>Recent events and their latest available assessment.</p>
          </div>
          <button
            className="button secondary"
            type="button"
            disabled={loading}
            onClick={async () => {
              setLoading(true);
              setError("");
              try {
                const data = await api.securityEvents({ limit: 50 });
                setHistory(data.events || []);
              } catch (err) {
                setError(err.message || "Could not refresh history.");
              } finally {
                setLoading(false);
              }
            }}
          >
            {loading ? "Refreshing…" : "Refresh"}
          </button>
        </div>

        {loading ? (
          <div className="message"><span className="spinner" /> Loading security events…</div>
        ) : history.length === 0 ? (
          <div className="empty-state">No security events have been recorded yet.</div>
        ) : (
          <div className="table-scroll security-table-wrap">
            <table className="security-table">
              <thead>
                <tr>
                  <th>Event</th>
                  <th>Account</th>
                  <th>Risk</th>
                  <th>Score</th>
                  <th>Status</th>
                  <th>Date</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {history.map((item) => (
                  <tr key={item.event.id} className="security-history-row">
                    <td><span className="type-pill">{item.event.event_type.replaceAll("_", " ")}</span></td>
                    <td className="mono">{item.event.account_id || "—"}</td>
                    <td><span className={`status-pill ${item.assessment?.risk_level || "neutral"}`}>{item.assessment?.risk_level || "Unknown"}</span></td>
                    <td>
                      {item.assessment?.overall_score == null
                        ? "—"
                        : item.assessment.overall_score}
                    </td>
                    <td><span className="status-pill neutral">{item.assessment?.assessment_status || "—"}</span></td>
                    <td>{formatDate(item.event.occurred_at)}</td>
                    <td>
                      <button
                        className="button secondary security-view-button"
                        type="button"
                        onClick={() => setSelected(item)}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </section>
  );
}



export default function App() {
  const [user, setUser] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [activePage, setActivePage] = useState("dashboard");
  const [riskTransaction, setRiskTransaction] = useState("");
  const [chatTransactionId, setChatTransactionId] = useState("");
  const [selectedUploadId, setSelectedUploadId] = useState(null);
  const [logoData, setLogoData] = useState("");
  useEffect(() => {
    if (!sessionStorage.getItem("tracera_access_token")) { setAuthChecked(true); return; }
    api.me().then((nextUser) => {
      setUser(nextUser);
      setActivePage(nextUser.role === "investigator" ? "dashboard" : "dashboard");
    }).catch(() => sessionStorage.removeItem("tracera_access_token")).finally(() => setAuthChecked(true));
  }, []);
  useEffect(() => {
    if (!user) return;
    let active = true;
    api.datasetUploads().then((uploads) => {
      if (!active) return;
      const preferred = uploads.find((upload) => upload.inserted > 0) || uploads[0];
      setSelectedUploadId((current) => current ?? preferred?.id ?? null);
    }).catch(() => {
      // The dashboard can still load if upload history is unavailable.
    });
    return () => { active = false; };
  }, [user]);
  if (!authChecked) return <div className="auth-loading">Loading secure workspace…</div>;
  if (!user) return <AuthenticationPage onAuthenticated={setUser} />;
  const navigation = navigationByRole[user.role] || [];
  const active = navigation.find((item) => item.id === activePage);
  function openRisk(id) {
    setRiskTransaction(String(id));
    setActivePage("risk");
  }
  function loadLogo(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = () => setLogoData(String(reader.result));
    reader.readAsDataURL(file);
  }
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <label className="brand-logo-slot" title="Upload your logo">
            <img src={logoData || traceraMark} alt={logoData ? "Custom Tracera AI logo" : "Tracera logo"} />
            <input type="file" accept="image/png,image/jpeg,image/svg+xml,image/webp" onChange={loadLogo} />
            <b>{logoData ? "Change" : "Logo"}</b>
          </label>
          <div><strong>Tracera AI</strong><small>FINANCIAL INTELLIGENCE</small></div>
        </div>
        <div className="nav-caption">WORKSPACE</div>
        <nav>{navigation.map((item) => <button key={item.id} aria-label={item.label} title={item.label} onClick={() => setActivePage(item.id)} className={`nav-item ${activePage === item.id ? "active" : ""}`}><span className="nav-mark">{item.mark}</span><span>{item.label}</span>{activePage === item.id && <i />}</button>)}</nav>
        <div className="sidebar-bottom"><span className="online-dot" /><span>Monitoring workspace</span><small>Tracera AI · Local</small></div>
      </aside>
      <main className="main-content">
        <header className="topbar"><div><span className="breadcrumbs">Workspace</span><span className="crumb-separator">/</span><strong>{active?.label}</strong></div><div className="user-badge"><span className="online-dot" /> {user.full_name} · {user.role} <button className="logout-button" onClick={() => { sessionStorage.removeItem("tracera_access_token"); setUser(null); }}>Sign out</button></div></header>
        <div className="content-area">
          {!active ? (
            <div className="message error-message" role="alert">Access denied. This page is not available for your role.</div>
          ) : (
            <>
              {activePage === "dashboard" && <DashboardPage user={user} selectedUploadId={selectedUploadId} />}
              {activePage === "transactions" && <TransactionsPage goToRisk={openRisk} user={user} onTransactionSelected={setChatTransactionId} selectedUploadId={selectedUploadId} onUploadSelected={setSelectedUploadId} />}
              {activePage === "risk" && <RiskPage initialTransaction={riskTransaction} onTransactionSelected={setChatTransactionId} />}
              {activePage === "network" && <NetworkPage />}
              {activePage === "cases" && <CasesPage user={user} />}
              {activePage === "reports" && <ReportsPage />}
              {activePage === "security" && <SecurityIntelligencePage />}
            </>
          )}
          <footer className="page-footer">Tracera AI Financial Intelligence Platform <span>·</span> Sample risk scores are for demonstration only</footer>
        </div>
      </main>
      <TraceraChatbot transactionContext={chatTransactionId ? { transaction_id: chatTransactionId } : null} />
    </div>
  );
}