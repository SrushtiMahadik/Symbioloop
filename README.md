# SymbioLoop – AI-Based Rubber Resource Exchange Platform

**Transforming Industrial Rubber Waste into Reusable Resources through Industrial Symbiosis.**

SymbioLoop is an AI-enabled industrial symbiosis platform designed for the rubber manufacturing industry. It connects industries generating reusable rubber waste with industries requiring those materials.

The platform supports industrial waste listing, material requirements, intelligent matching, exchange tracking, demand forecasting, sustainability analytics and AI-assisted industrial information retrieval.

**Project Type:** BE Final-Year Project  
**Institution:** Ajeenkya DY Patil School of Engineering, Pune

---

## 1. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, JavaScript, react-router-dom, lucide-react |
| Backend | Python, FastAPI |
| ORM | SQLAlchemy |
| Database | MySQL 8 / SQLite fallback |
| Authentication | Email/password, JWT bearer tokens |
| Data Processing | Pandas, NumPy |
| Machine Learning | scikit-learn |
| Image Processing | scikit-image (HOG + SVM prototype) |
| AI Integration | LLM and RAG modules |
| Forecasting | Python-based forecasting and statistical methods |

## 2. Implemented Modules

### 2.1 Authentication and Industry Profiles
- Industry registration and login.
- Password hashing and JWT-based authentication.
- Authenticated API access.
- Industry profile management.
- Industry location and coordinate information.

**Status:** Implemented.

### 2.2 Waste and Material Requirement Management
- Create, view, edit and delete rubber waste listings.
- Specify material type, quantity, quality and location.
- Add optional price per kilogram.
- Publish and manage material requirements.
- Track listing and requirement availability.

**Status:** Implemented.

### 2.3 Smart Matching and Supplier Ranking

The matching engine identifies compatible industrial waste suppliers and buyers.

Matching criteria include:
- Material compatibility.
- Quality compatibility.
- Available and required quantities.
- Price per kilogram.
- Supplier and buyer geographical distance.
- Suggested exchange quantity.

The system calculates compatibility scores using configurable weighted criteria and ranks matching opportunities.

It also provides:
- Score breakdown.
- Matching explanations.
- Price availability indicators.
- Distance information.
- Suggested exchange quantities.

The current scoring system is rule-based, not a trained ML model. Geographical distance is based on available coordinates and straight-line distance.

**Status:** Implemented at backend level. Buyer/supplier interface integration requires end-to-end validation.

### 2.4 Exchange Tracker

The exchange module manages the lifecycle of industrial material exchanges.

Implemented capabilities:
- Create exchange requests.
- Accept or reject requests.
- Cancel eligible requests.
- Mark accepted exchanges as completed.
- Generate exchange reference IDs.
- Maintain exchange status history.
- Identify buyer and supplier.
- Send exchange-related notifications.
- Deduct exchanged quantities after completion.
- Update waste listing and material requirement status.

Exchange statuses:
- Requested
- Accepted
- Rejected
- Completed
- Cancelled

The backend enforces exchange permissions and quantity validation.

**Status:** Backend workflow implemented. Full integration with buyer and supplier panels must be verified.

### 2.5 Image Classification

The image-classification module is intended to identify rubber waste materials from uploaded images.

The documented prototype uses:
- HOG image feature extraction.
- SVM classification.
- Python image-processing libraries.
- A FastAPI integration setup.

Target rubber categories:
- NBR
- EPDM
- SBR

A verified trained model and reliable prediction accuracy have not yet been established. MobileNetV2 implementation, dataset expansion, confidence evaluation and final API integration remain planned tasks.

**Status:** Prototype / incomplete.

### 2.6 AI Chatbot and RAG

SymbioAI is designed to help industries interact with SymbioLoop using natural-language questions.

The backend contains:
- LLM integration module.
- RAG module.
- Shared document context.
- Authenticated company-specific database context.
- Context-grounded response instructions.
- Restrictions against inventing prices, quantities and industrial records.

Planned chatbot capabilities include:
- Answering industrial rubber material questions.
- Retrieving relevant technical documents.
- Finding available waste listings.
- Displaying material requirements.
- Retrieving matching opportunities.
- Checking exchange status.
- Answering questions about company-specific platform data.

Private company records must remain scoped to the authenticated industry.

**Status:** LLM/RAG integration components present in the backend. Provider configuration, retrieval quality and complete end-to-end chatbot validation remain to be confirmed.

### 2.7 Demand Forecasting

The forecasting module supports:
- Monthly demand analysis.
- Forecast generation.
- Synthetic dataset analysis.
- Live waste-listing history as a data source.
- Forecast warnings and data-source identification.

The current forecasting implementation is a baseline and should not be represented as a validated predictive ML model.

Further improvements include model comparison, shortage prediction and environmental impact forecasting.

**Status:** Baseline implemented; advanced ML forecasting pending.

### 2.8 Cost and Route Optimization

The optimization module evaluates compatible waste and requirement combinations.

It considers:
- Supplier and buyer locations.
- Material compatibility.
- Quality requirements.
- Exchange quantities.
- Estimated geographical distance.
- Configurable transportation cost per kilometre.
- Estimated transportation cost per kilogram.

The current calculation uses straight-line distance rather than actual road-network routing.

**Status:** Baseline implemented.

### 2.9 Sustainability Analytics

The sustainability module supports:
- Rubber reuse tracking.
- Landfill diversion estimates.
- Monthly sustainability trends.
- Material-wise summaries.
- Estimated CO₂-equivalent impact.

Environmental calculations depend on configurable emission factors. Placeholder values must not be presented as scientifically validated impact measurements.

**Status:** Implemented baseline; emission-factor validation required.

### 2.10 Industrial Data Analytics

The industrial-data module analyses the bundled Certificate of Analysis (COA) dataset.

Features:
- Product-wise record counts.
- Quality parameter statistics.
- Average, minimum and maximum observed values.
- Specification comparisons.
- Out-of-specification counts.

The bundled expanded dataset is synthetic and is intended for demonstration and development.

**Status:** Implemented.

### 2.11 Dashboard

The dashboard provides a summary of platform activity and industrial exchange information.

**Status:** Implemented baseline.

---

## 3. Project Structure

```text
Symbioloop/
│
├── src/
│   ├── pages/
│   ├── components/
│   ├── api.js
│   └── ...
│
├── backend/
│   ├── main.py
│   ├── matching.py
│   ├── ai_llm.py
│   ├── rag.py
│   ├── forecasting.py
│   ├── sustainability.py
│   ├── schema_mysql.sql
│   ├── seed_demo_exchanges.py
│   ├── test_sustainability.py
│   ├── test_forecasting.py
│   ├── test_dataset.py
│   ├── data/
│   ├── documents/
│   ├── dataset/
│   └── models/
│
├── .env.example
├── .gitignore
├── AI_IMAGE_MODULE_SETUP.md
├── COMPLETION_STATUS.md
├── START_SYMBIOLOOP.bat
├── run_backend.bat
├── run_frontend.bat
└── README.md
```

## 4. Installation and Setup

### Requirements
- Python 3.11 or 3.12.
- Node.js 20 LTS.
- npm.
- MySQL 8 (optional; SQLite fallback supported).

### Backend

```powershell
cd backend

py -3.12 -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

copy .env.example .env

python -m uvicorn main:app --reload
```

Backend:
- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/health

### Frontend

From the project root in another terminal:

```powershell
npm install

npm run dev
```

Open the Vite URL shown in the terminal.

The backend and frontend must both be running.

## 5. Database Configuration

The application supports MySQL 8 and SQLite.

When `DATABASE_URL` is not configured, the backend uses a local SQLite database.

For MySQL:
1. Open MySQL Workbench.
2. Execute `backend/schema_mysql.sql`.
3. Configure `DATABASE_URL` in `backend/.env`.
4. Set a secure random `JWT_SECRET`.
5. Restart the backend.

## 6. Environment Variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Database connection |
| `JWT_SECRET` | JWT signing secret |
| `TOKEN_MINUTES` | Authentication token lifetime |
| `CORS_ORIGINS` | Allowed frontend origins |
| `CO2_FACTOR_DEFAULT` | Default environmental impact factor |
| `CO2_FACTORS_JSON` | Material-specific emission factors |
| `CO2_FACTOR_SOURCE` | Source citation for emission factors |
| LLM provider credentials | Configure according to the actual provider used by `ai_llm.py` |

Never commit `.env` files or API credentials.

## 7. Main API Endpoints

| Module | Endpoint |
|---|---|
| Authentication | `/api/auth/register`, `/api/auth/login`, `/api/auth/me` |
| Industry Profile | `/api/profile` |
| Industries | `/api/industries` |
| Waste Listings | `/api/waste` |
| Requirements | `/api/requirements` |
| Smart Matching | `/api/matches` |
| Exchange Tracker | `/api/exchanges` |
| Notifications | `/api/notifications` |
| Dashboard | `/api/dashboard` |
| Forecasting | `/api/forecast` |
| Optimization | `/api/optimization` |
| Sustainability | `/api/sustainability` |
| Industrial Data | `/api/industrial-data/summary` |
| AI Assistant | `/api/assistant` |

Refer to `/docs` for the latest endpoint request and response schemas.

## 8. Development Roadmap

### Priority 1 – Core Demonstration

| Module | Remaining work |
|---|---|
| Exchange Tracker | Verify all lifecycle actions and connect buyer/supplier panels end to end |
| Smart Matching | Validate price/location ranking, score explanations and interface integration |
| Image Classification | Expand labelled dataset, implement MobileNetV2 for NBR/EPDM/SBR, evaluate confidence and integrate FastAPI |
| AI Chatbot | Complete and validate LLM provider, database retrieval and RAG pipeline |

### Priority 2 – System Completion

| Module | Remaining work |
|---|---|
| Payments | Razorpay integration, order creation, payment verification, transaction storage and history |
| Admin Panel | Admin authentication, dashboard, user management, supplier/buyer management, exchanges, payments and API integration |
| Forecasting | Advanced ML forecasting, shortage prediction and environmental impact forecasting |

### Priority 3 – Enhancements

- Digital receipts and refunds.
- Admin activity logs.
- Quality prediction using industrial test data.
- Road-network route optimization.
- Improved price recommendation.
- AI-based industrial recommendations.
- Interactive charts and reports.
- Dashboard and UI/UX improvements.

**Quality prediction priority:** Move this module to Priority 1 if verified Star Enterprises test data becomes available early or if required by the project guide.

## 9. Current Limitations

- Synthetic COA data is for demonstration only.
- Forecasting requires sufficient real industrial history for meaningful validation.
- The image classifier does not yet have a verified production-quality trained model.
- Matching scores are rule-based, not learned predictions.
- Transport estimates use straight-line distance.
- Environmental impact estimates require validated emission factors.
- LLM/RAG responses require provider and retrieval validation.
- Razorpay payments and the administrative system remain planned features.
- Production deployment requires security review, backups, HTTPS and monitoring.

## 10. Testing and Validation

Before final demonstration, verify:

1. Registration and login.
2. Two separate industry accounts.
3. Waste and requirement creation.
4. Price-aware supplier ranking.
5. Buyer/supplier exchange workflows.
6. Exchange history and notifications.
7. Correct quantity deduction.
8. Forecasting with synthetic and live database sources.
9. Sustainability calculations.
10. Industrial-data summaries.
11. Image-classification performance.
12. LLM/RAG responses with database and document retrieval.
13. Authorization and company-data privacy.

## 11. Git Workflow

Create feature branches from the latest main branch:

```bash
git checkout main
git pull origin main
git checkout -b feature/module-name
```

Push and open a Pull Request:

```bash
git add .
git commit -m "Implement module updates"
git push -u origin feature/module-name
```

Never commit:
- `.env`
- `.venv/`
- `node_modules/`
- `*.db`
- API keys and passwords.

---

**SymbioLoop – Closing the Loop in Industrial Rubber Resource Utilization.**
