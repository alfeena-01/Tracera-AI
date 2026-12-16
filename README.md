# Tracera AI

### Intelligent Financial Crime Detection & Investigation Platform

\<p align="center">   \<strong>Detect suspicious patterns. Understand financial risk. Investigate with confidence.\</strong> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Platform-FinTech-2563EB?style=for-the-badge](https://img.shields.io/badge/Platform-FinTech-2563EB?style=for-the-badge)" alt="FinTech">   \<img src="[https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge)" alt="FastAPI">   \<img src="[https://img.shields.io/badge/Frontend-React-61DAFB?style=for-the-badge](https://img.shields.io/badge/Frontend-React-61DAFB?style=for-the-badge)" alt="React">   \<img src="[https://img.shields.io/badge/ML-Fraud%20%26%20Anomaly%20Detection-7C3AED?style=for-the-badge](https://img.shields.io/badge/ML-Fraud%20%26%20Anomaly%20Detection-7C3AED?style=for-the-badge)" alt="Machine Learning">   \<img src="[https://img.shields.io/badge/Status-Prototype-orange?style=for-the-badge](https://img.shields.io/badge/Status-Prototype-orange?style=for-the-badge)" alt="Prototype"> \</p>

---

## Overview

**Tracera AI** is an AI-powered financial intelligence and investigation platform designed to help financial institutions identify suspicious transaction patterns, assess financial risk, explore account relationships, and organise investigations through a unified analyst workspace.

Traditional transaction monitoring can generate large volumes of activity that require manual examination. Tracera AI combines machine learning, anomaly detection, risk assessment, account-network analysis, and investigation workflows to help analysts prioritise activity that deserves closer attention.

Rather than treating an AI prediction as a final fraud decision, Tracera AI presents risk signals and supporting information to assist human investigation.

## The Problem

Financial institutions process large numbers of transactions every day. Identifying potentially suspicious activity can be challenging because:

- Suspicious transactions may be hidden among legitimate activity.
- Unusual transaction behaviour may not be obvious from a single record.
- Accounts can be connected through multiple transaction relationships.
- Analysts need supporting evidence to understand why an activity was flagged.
- Investigation findings need to be organised and documented.

## Our Solution

Tracera AI brings multiple financial intelligence capabilities into one workspace.

It helps analysts:

- Analyse transaction datasets.
- Identify potentially fraudulent transactions.
- Detect unusual transaction behaviour.
- Calculate combined transaction risk scores.
- Explore relationships between connected accounts.
- Review security-related events.
- Create investigation cases and record findings.
- Ask the AI assistant questions about transactions and platform intelligence.

## Key Features

### 1. Transaction Monitoring

Import transaction datasets and explore transaction activity through a central monitoring workspace.

- Transaction dataset import.
- Transaction records and account details.
- Transaction filtering and review.
- Fraud-label and risk information where available.
- Historical transaction analysis.

### 2. AI-Based Fraud Detection

Use a machine-learning classification model to estimate the probability that a transaction belongs to a fraudulent class.

The project includes a Logistic Regression model trained and evaluated using PaySim data.

Reported model evaluation:

- ROC-AUC: **0.9777**
- Average Precision: **0.6086**
- Classification threshold: **0.141355**

These metrics describe evaluation on the project's PaySim evaluation data. They should not be interpreted as guaranteed performance on real banking transactions.

### 3. Anomaly Detection

Use anomaly detection to identify transaction behaviour that differs from observed patterns.

Anomaly signals complement fraud classification. An unusual transaction is not automatically fraudulent.

### 4. Risk Analysis

Tracera AI combines available risk signals into an overall risk score to help prioritise transactions for analyst review.

The current risk calculation uses these components:

| Risk component              | Weight |
| --------------------------- | -----: |
| Fraud probability           |    35% |
| Anomaly score               |    25% |
| Account behaviour deviation |    20% |
| Account network risk        |    20% |

When a component is unavailable, the remaining available weights are adjusted.

The overall score is a decision-support indicator, not a confirmed fraud verdict.

### 5. Account Network Intelligence

Explore relationships between accounts through transaction connections.

- Identify connected accounts.
- Explore relationships across multiple network depths.
- Highlight suspicious connections using available fraud labels and risk assessments.
- Support investigation of potentially related activity.

A shared transaction path is a relationship signal, not proof of coordinated fraud.

### 6. Investigation Case Management

Organise suspicious activity into investigation cases.

- Create investigation cases.
- Link cases to transactions.
- Set priorities and statuses.
- Record investigation notes.
- Review case information in the analyst workspace.

### 7. Security Intelligence

Review security-related events through a dedicated workspace.

The prototype supports security-event assessment for areas such as:

- Login security.
- Phishing-related reports.
- Device changes.
- Transaction security.

These capabilities support analyst review of submitted security events. They should not be confused with a fully integrated, automatically monitored banking security infrastructure.

### 8. Tracera AI Assistant

An integrated assistant helps analysts understand platform information and investigate transaction records.

It supports questions about:

- Fraud detection and anomaly detection.
- Risk-score interpretation.
- Transaction summaries.
- Transaction amounts and account details.
- Account networks.
- Investigation workflows.
- Security events.

Transaction-specific responses use available transaction records. The assistant provides decision support and does not independently establish fraud.

### 9. Role-Based Access

The application supports role-based access for different workspace responsibilities, including:

- Administrator
- Analyst
- Investigator

Access to protected functionality is controlled through backend authentication and authorisation.

---

## System Architecture

```text
                 TRACERA AI
                      |
          +-----------+-----------+
          |                       |
     React Frontend          FastAPI Backend
          |                       |
          |              +--------+--------+
          |              |        |        |
          |          REST API  Auth API  AI Services
          |              |        |        |
          |              +--------+--------+
          |                       |
          |             Intelligence Engines
          |                       |
          |        +--------------+--------------+
          |        |              |              |
          |   Fraud Detection  Anomaly       Risk Analysis
          |                    Detection
          |                       |
          |                Account Network
          |                Intelligence
          |                       |
          +-----------------------+
                                  |
                         SQLAlchemy / SQLite
                                  |
                       Transaction & Case Data
```

## Technology Stack

| Layer                | Technologies             |
| -------------------- | ------------------------ |
| Frontend             | React, JavaScript, CSS   |
| Backend              | Python, FastAPI          |
| API communication    | REST API                 |
| Machine learning     | Scikit-learn             |
| Fraud classification | Logistic Regression      |
| Anomaly detection    | Isolation Forest         |
| Data processing      | Pandas, NumPy            |
| Database             | SQLite                   |
| ORM                  | SQLAlchemy               |
| Authentication       | JWT-based authentication |

## Application Workflow

1. **Import:** Load a transaction dataset into the platform.
2. **Process:** Validate and prepare transaction records.
3. **Detect:** Apply fraud classification and anomaly detection.
4. **Assess:** Combine available signals into transaction risk assessments.
5. **Explore:** Examine connected accounts and transaction relationships.
6. **Investigate:** Review suspicious activity and supporting information.
7. **Document:** Create investigation cases and record findings.
8. **Assist:** Use the AI assistant to understand transaction evidence and platform results.

## Project Structure

```text
Tracera-AI/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── docs/
│
├── test_data/
│
├── .github/
│
├── .gitignore
├── CONTRIBUTING.md
└── README.md
```

## Getting Started

### Prerequisites

Install the following:

- Python 3.11 or a compatible version supported by the backend dependencies.
- Node.js and npm.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

### 2. Set up the backend

```bash
cd backend

python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Start the backend from the backend directory:

```bash
uvicorn app.main:app --reload --port 8001
```

Backend API documentation:

```text
http://127.0.0.1:8001/docs
```

### 3. Set up the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local frontend address printed by Vite in the terminal.

> Configuration values, environment variables and any required model or dataset files must be prepared according to the project setup instructions. Never commit private environment files or credentials.

---

## Model Evaluation & Dataset

The project uses PaySim data for fraud-model training and evaluation.

The integrated demonstration dataset is synthetic. Results from synthetic datasets do not establish real-world banking performance.

Reported evaluation metrics should always be interpreted in the context of their dataset, class distribution, evaluation methodology and selected threshold.

## Security & Responsible AI

Tracera AI is designed as a human-in-the-loop decision-support prototype.

Important principles:

- AI predictions are not proof of fraud.
- An anomaly does not automatically mean malicious activity.
- Analysts should verify supporting evidence before taking action.
- Access to protected application features is role-controlled.
- Secrets, credentials and private configuration must be kept outside source control.
- Dataset labels must be distinguished from independently verified findings.

**Current scope:** This is a prototype, not a production-certified banking platform. Real-world deployment would require additional security reviews, operational monitoring, integrations, compliance controls, validation and testing with appropriate financial data.

## Testing

The backend includes automated tests covering API behaviour, authentication, security events, transaction analysis and intelligence services.

Run backend tests:

```bash
python -m pytest -q
```

Run the frontend production build:

```bash
cd frontend
npm run build
```

## Future Enhancements

Potential future development includes:

- Integration with real-time banking transaction streams.
- Automated authentication and device-security event integrations.
- Advanced graph-based financial crime detection.
- Explainable AI and richer investigation evidence.
- Advanced alert prioritisation.
- Scalable database and deployment architecture.
- Expanded validation using appropriately governed real-world datasets.

## Team

**Team:** Anomaly Hunters

**Project:** Tracera AI

Developed as a financial intelligence and fraud investigation prototype for the AIGNITE 2026 hackathon.

## Contributing

Contributions, suggestions and improvements are welcome.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes.

## License

A license has not yet been specified. All rights remain with the respective project contributors until a license is added.

---

\<p align="center">
&#x20; \<strong>TRACERA AI\</strong>\<br>
&#x20; Intelligent Financial Crime Detection & Investigation
\</p>
