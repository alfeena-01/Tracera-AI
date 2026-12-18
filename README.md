# 🔍 TRACERA AI

### Intelligent Financial Crime Detection & Investigation Platform

**Detect suspicious patterns. Understand financial risk. Investigate with confidence.**

An AI-powered financial intelligence platform combining machine learning, anomaly detection, risk analysis and account-network intelligence to support smarter financial investigations.

![FinTech](https://img.shields.io/badge/PLATFORM-FINTECH-2563EB?style=for-the-badge)
![Artificial Intelligence](https://img.shields.io/badge/ARTIFICIAL_INTELLIGENCE-FINANCIAL_INTELLIGENCE-7C3AED?style=for-the-badge)
![Hackathon Prototype](https://img.shields.io/badge/STATUS-HACKATHON_PROTOTYPE-orange?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)

[Repository](https://github.com/alfeena-01/Tracera-AI) • [Documentation](https://github.com/alfeena-01/Tracera-AI/tree/main/docs) • [Contributing](https://github.com/alfeena-01/Tracera-AI/blob/main/CONTRIBUTING.md)

---

## 🌐 01. Overview

**Tracera AI** is an intelligent financial crime detection and investigation platform designed to help financial analysts identify suspicious transaction patterns, assess financial risk, discover relationships between accounts and organise investigations through a unified workspace.

Financial institutions process enormous volumes of transactions. Detecting suspicious behaviour is not simply a matter of identifying one unusual transaction. It often requires examining transaction patterns, account behaviour, relationships between accounts and supporting evidence.

Tracera AI brings these intelligence capabilities together through a combination of machine learning, anomaly detection, risk assessment and investigation management.

Rather than treating an AI prediction as a final fraud verdict, the platform presents risk signals and supporting information to help human analysts make more informed investigation decisions.

### 💡 Our Vision

> Transform complex financial transaction data into actionable intelligence that helps analysts detect, understand and investigate suspicious financial activity.

---

## 🚨 02. The Problem

Traditional financial transaction monitoring faces several challenges:

| Challenge | Why it matters |
|---|---|
| High transaction volumes | Manual examination becomes difficult at scale. |
| Hidden suspicious patterns | Individual transactions may appear normal when examined separately. |
| Complex account relationships | Suspicious activity can involve multiple connected accounts. |
| Limited investigation context | Analysts need understandable reasons behind risk alerts. |
| Investigation management | Findings and evidence need to be organised and documented. |

**The challenge is not only detecting suspicious activity. It is understanding why it matters.**

## 💎 03. Our Solution

Tracera AI provides an integrated financial intelligence workspace that combines:

- Machine-learning-based fraud classification.
- Unusual transaction behaviour detection.
- Multi-signal transaction risk assessment.
- Account relationship and network exploration.
- Security-event assessment.
- Investigation case management.
- An integrated AI assistant.
- Role-based access control.

The result is a decision-support platform that helps analysts move from transaction monitoring to investigation.

---

## ⚡ 04. Platform Capabilities

### 01 — 📊 Intelligent Transaction Monitoring

A central workspace for importing, exploring and reviewing transaction activity.

**Capabilities**

- Transaction dataset import.
- Transaction and account information.
- Transaction filtering and review.
- Fraud-label and risk information where available.
- Historical transaction analysis.

### 02 — 🤖 AI-Based Fraud Detection

Tracera AI uses a Logistic Regression classification model trained and evaluated using the PaySim synthetic financial transaction dataset.

The model estimates the probability that a transaction belongs to a fraudulent class.

**Reported model evaluation**

| Evaluation Metric | Result |
|---|---:|
| ROC-AUC | **0.9777** |
| Average Precision | **0.6086** |
| Classification Threshold | **0.141355** |

These metrics describe evaluation on the project's PaySim evaluation data. They are not guarantees of performance on real banking transactions.

### 03 — 🔬 Anomaly Detection

Fraud classification alone cannot identify every unusual pattern.

Tracera AI also incorporates an Isolation Forest-based anomaly detection approach to identify transaction behaviour that differs from observed patterns.

Anomaly signals complement fraud classification and provide another perspective for investigation.

**Important:** An unusual transaction is not automatically fraudulent.

### 04 — 🎯 Multi-Signal Risk Analysis

Tracera AI combines multiple available intelligence signals into an overall transaction risk score.

**Current risk-scoring methodology**

| Risk Component | Weight |
|---|---:|
| Fraud Probability | 35% |
| Anomaly Score | 25% |
| Account Behaviour Deviation | 20% |
| Account Network Risk | 20% |

When a component is unavailable, the remaining available weights are adjusted.

The overall score is categorized using the existing score bands: low below 30, medium from 30 to below 60, high from 60 to below 80, and critical at 80 or above. The separate fraud/legitimate model classification continues to use the trained model's calibrated decision threshold. A high or critical saved assessment opens an alert.

The resulting score helps analysts prioritise activity for further review. It is not a confirmed fraud verdict, and ground-truth `isFraud` labels are not model input features.

### 05 — 🕸️ Account Network Intelligence

Financial crime investigations may involve relationships between multiple accounts.

Tracera AI provides account-network exploration through transaction relationships.

**Capabilities**

- Identify connected accounts.
- Explore relationships across multiple network depths.
- Examine suspicious connections using available fraud labels and risk assessments.
- Support investigation of potentially related transaction activity.

A shared transaction path is a relationship signal, not proof of coordinated fraud.

### 06 — 🗂️ Investigation Case Management

Turn suspicious activity into organised investigation records.

**Capabilities**

- Create investigation cases.
- Link cases to transactions.
- Set priorities and statuses.
- Record investigation notes.
- Review case information through the analyst workspace.

### 07 — 🛡️ Security Intelligence

A dedicated workspace for reviewing security-related events.

The prototype supports assessment of submitted events involving:

- Login security.
- Phishing-related reports.
- Device changes.
- Transaction security.

These features support analyst review of security events. They do not represent a fully integrated, automatically monitored banking security infrastructure.

### 08 — 💬 Tracera AI Assistant

An integrated assistant helps analysts understand platform information and investigate transaction records.

It supports questions involving:

- Fraud and anomaly detection.
- Risk-score interpretation.
- Transaction summaries.
- Transaction amounts and account details.
- Account-network information.
- Investigation workflows.
- Security events.

The assistant uses available transaction information when responding to transaction-specific questions. It is a decision-support tool, not an independent fraud-verification system.

### 09 — 🔐 Role-Based Access Control

Tracera AI supports role-based access for different workspace responsibilities.

| Role | Responsibility |
|---|---|
| Administrator | Application and access management |
| Analyst | Transaction monitoring and risk review |
| Investigator | Investigation and case-related activities |

Protected functionality is controlled through backend authentication and authorisation.

---

## 🏗️ 05. System Architecture

Tracera AI follows a frontend-backend architecture with dedicated intelligence services.

```mermaid
flowchart TB
    A["TRACERA AI PLATFORM"]

    A --> B["React Frontend"]
    B --> C["FastAPI Backend"]

    C --> D["REST API"]
    C --> E["Authentication & Authorisation"]
    C --> F["Intelligence Services"]

    F --> G["Fraud Classification"]
    F --> H["Anomaly Detection"]
    F --> I["Risk Analysis"]
    F --> J["Account Network Intelligence"]
    F --> K["AI Assistant"]
    F --> L["Security Intelligence"]

    D --> M["Transaction & Case Management"]

    G --> N["SQLAlchemy / SQLite"]
    H --> N
    I --> N
    J --> N
    M --> N
```

### Architecture Overview

| Layer | Responsibility |
|---|---|
| Presentation | React-based analyst workspace |
| API | FastAPI endpoints and request handling |
| Security | Authentication and role-based authorisation |
| Intelligence | Fraud classification, anomaly detection and risk analysis |
| Network | Account relationship exploration |
| Persistence | SQLAlchemy and SQLite |
| Data Processing | Transaction validation and preparation |

---

## 🔄 06. How Tracera AI Works

The platform follows an investigation-oriented workflow:

```mermaid
flowchart TD
    A["Import Transaction Dataset"]
    B["Validate and Prepare Data"]
    C["Fraud Classification"]
    D["Anomaly Detection"]
    E["Combined Risk Assessment"]
    F["Account Network Exploration"]
    G["Analyst Investigation"]
    H["Create Case and Record Findings"]

    A --> B
    B --> C
    B --> D
    C --> E
    D --> E
    E --> F
    F --> G
    G --> H
```

| Stage | Process |
|---|---|
| 1. Import | Load transaction data into the platform. |
| 2. Process | Validate and prepare transaction records. |
| 3. Detect | Apply fraud classification and anomaly detection. |
| 4. Assess | Combine available risk signals. |
| 5. Explore | Examine connected accounts and relationships. |
| 6. Investigate | Review suspicious activity and supporting information. |
| 7. Document | Create cases and record investigation findings. |
| 8. Assist | Use the AI assistant to understand available evidence. |

---

## 🧰 07. Technology Stack

### Frontend & User Interface

![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)

### Backend & API

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)

### Machine Learning & Data Processing

![Scikit-learn](https://img.shields.io/badge/Scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)

### Database & Version Control

![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)

### Technology Breakdown

| Category | Technology |
|---|---|
| Frontend | React, JavaScript, HTML, CSS |
| Build Tool | Vite |
| Backend | Python, FastAPI |
| API Communication | REST API |
| Machine Learning | Scikit-learn |
| Fraud Classification | Logistic Regression |
| Anomaly Detection | Isolation Forest |
| Data Processing | Pandas, NumPy |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT-based authentication |
| Version Control | Git, GitHub |

### Node.js Integration SDK

The repository includes an experimental npm SDK in [`tracera-ai-sdk/`](./tracera-ai-sdk/) and an Express integration demo in [`tracera-sdk-demo/`](./tracera-sdk-demo/). The demo sends browser submissions to Express, which calls the SDK; the SDK then uses the existing authenticated `POST /api/transactions/ingest` endpoint. Tracera's backend stores the transaction and returns its risk assessment. The SDK does not include or simulate the fraud model; see the linked guides for setup and the complete request flow.

---

## 📁 08. Project Structure

```text
Tracera-AI/
│
├── .github/
│   ├── workflows/
│   └── PULL_REQUEST_TEMPLATE.md
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── data/
│   ├── extensions/
│   ├── ml/
│   │   ├── saved_models/
│   │   ├── train.py
│   │   ├── evaluate.py
│   │   └── validate_model.py
│   │
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── utils/
│   │   └── App.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│   ├── architecture.md
│   ├── database_design.md
│   ├── dataset_documentation.md
│   ├── model_card.md
│   ├── model_evaluation.md
│   ├── risk_methodology.md
│   └── user_manual.md
│
├── test_data/
├── .gitignore
├── CONTRIBUTING.md
└── README.md
```

---

## 🚀 09. Getting Started

### Prerequisites

Install the following tools:

- Python 3.11 or a compatible version supported by the backend dependencies.
- Node.js and npm.
- Git.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/alfeena-01/Tracera-AI.git
cd Tracera-AI
```

### Step 2 — Set Up the Backend

Open a terminal:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Start the backend server:

```bash
uvicorn app.main:app --reload --port 8001
```

**Backend API documentation:**

[http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)

### Step 3 — Set Up the Frontend

Open another terminal from the project root:

```bash
cd frontend
npm install
npm run dev
```

Open the local frontend address printed by Vite.

> Configuration values, environment variables, and any required model or dataset files must be prepared according to the project setup instructions. Never commit private environment files or credentials.

---

## 🧪 10. Testing & Quality Assurance

Tracera AI includes automated backend tests covering important application components, including:

- API behaviour.
- Authentication and security.
- Fraud and anomaly detection.
- Account behaviour.
- Account-network intelligence.
- Risk scoring.
- Security events.
- AI assistant functionality.

### Run Backend Tests

From the backend directory:

```bash
python -m pytest -q
```

### Build the Frontend

From the frontend directory:

```bash
npm run build
```

---

## 📈 11. Dataset & Model Evaluation

The fraud classification model uses the PaySim synthetic financial transaction dataset for training and evaluation.

The integrated demonstration data is also synthetic.

Model evaluation metrics must be interpreted in the context of:

- Dataset characteristics.
- Class imbalance.
- Training and evaluation methodology.
- Classification threshold.
- Differences between synthetic and real financial activity.

Synthetic-data performance does not establish real-world banking performance.

---

## 🔒 12. Security & Responsible AI

Tracera AI follows a human-in-the-loop decision-support approach.

**Responsible use principles:**

- AI predictions are not proof of fraud.
- An anomaly does not automatically indicate malicious activity.
- Analysts should examine supporting evidence before taking action.
- Access to protected application features is role-controlled.
- Secrets and private configuration must remain outside source control.
- Dataset labels must be distinguished from independently verified findings.

**Prototype status:** Tracera AI is a hackathon prototype, not a production-certified banking platform. Real-world deployment would require additional security reviews, operational monitoring, integrations, compliance controls and validation using appropriately governed financial data.

---

## 🔮 13. Future Enhancements

Potential areas of future development include:

- Real-time banking transaction-stream integration.
- Automated authentication and device-security event integrations.
- Advanced graph-based financial crime detection.
- Explainable AI and richer investigation evidence.
- Advanced alert prioritisation.
- Scalable database and deployment architecture.
- Expanded validation using appropriately governed real-world datasets.

---

## 👥 14. Team

**TEAM ANOMALY HUNTERS**

**Project:** Tracera AI  
**Event:** AIGNITE 2026 Hackathon

Developed as an intelligent financial intelligence and fraud investigation prototype.

---

## 🤝 15. Contributing

Contributions, suggestions and improvements are welcome.

Please read our [Contributing Guidelines](https://github.com/alfeena-01/Tracera-AI/blob/main/CONTRIBUTING.md) before submitting changes.

## 📄 16. License

A license has not yet been specified. All rights remain with the respective project contributors until a license is added.

---

### 🔍 TRACERA AI

**Intelligent Financial Crime Detection & Investigation**

*Turning financial data into actionable intelligence.*

⭐ Built with innovation by Team Anomaly Hunters