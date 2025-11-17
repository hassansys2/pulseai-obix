# OBIX TEST API – AI-Enhanced Perinatal Monitoring Backend

This project is a mini test sample **perinatal monitoring backend** inspired by OBIX and maternity healthcare workflows. It includes:

- Patient management
- Fetal monitoring via real-time data
- Risk analysis using both **rule-based logic** and a **trained ONNX ML model**

Built with **FastAPI**, **Postgres**, and **ONNX Runtime**, it showcases full-stack API development, integration of ML into production systems, and modern cloud-ready design.

---

## 🚀 Features

- JWT-secured API with OAuth2 Password Flow
- Patient registration and monitoring
- Fetal reading ingestion (heart rate, contraction intensity)
- Risk scoring:
  - Rule-based engine
  - ONNX ML model (logistic regression)
- Database persistence using Docker volumes
- Swagger UI at `/docs` for API testing
- Model diagnostics via `/ml/info`
- Health check endpoint
- Unit tests (`pytest`)
- Logging for runtime monitoring and ML inference

---

## 🧱 Architecture Overview

```text
+------------------------+
|      FastAPI API       |
|  /patients, /auth,     |
|  /readings, /risk      |
|  /ml/info, /health     |
+------------------------+
           |
           v
+------------------------+
|   PostgreSQL Database  |
| Persistence w/ Docker  |
+------------------------+
           |
           v
+------------------------+
|   ONNX ML Inference    |
| via onnxruntime (CPU)  |
+------------------------+
```

---

## 🛠️ Tech Stack

| Layer         | Technology                           |
|---------------|---------------------------------------|
| API Framework | FastAPI                               |
| Database      | PostgreSQL                            |
| ORM           | SQLAlchemy                            |
| Auth          | OAuth2 + JWT + Passlib Hashing        |
| AI Model      | scikit-learn → ONNX Runtime          |
| Container     | Docker, Docker Compose                |
| Testing       | pytest                                |
| Docs          | Swagger (OpenAPI)                     |

---

## 📂 Project Structure

```text
/
├── app/
│   ├── main.py             # FastAPI entrypoint
│   ├── models.py           # SQLAlchemy models
│   ├── schemas.py          # Pydantic schemas
│   ├── ml_model.py         # ONNX model loader + predictor
│   ├── database.py         # DB session/engine
│   ├── routers/
│   │   ├── auth.py
│   │   ├── patients.py
│   │   ├── readings.py
│   │   └── risk.py
├── ml/
│   ├── train_fetal_risk_model.py
│   └── requirements.txt
├── models/
│   └── fetal_risk.onnx     # Generated ONNX model
├── tests/
│   └── test_risk_logic.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 🔧 Setup & Usage

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/obix-test-api.git
cd obix-test-api
```

---

### 2. Train the ML Model (ONNX)

This step only needs to be done once.

#### Create virtual environment

```bash
cd ml
python -m venv venv-ml
source venv-ml/bin/activate  # macOS/Linux
# .\venv-ml\Scripts\activate  # Windows
```

#### Install ML dependencies

```bash
pip install -r requirements.txt
```

#### Train and export ONNX model

```bash
python train_fetal_risk_model.py
```

This outputs `models/fetal_risk.onnx`.

---

### 3. Start the API (Docker)

```bash
cd ..
docker-compose up --build
```

### 4. Start the Pytest for API (Docker)

```bash
docker compose --profile test run --rm test
```

Services:
- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Database: `postgresql://obix_user:obix_pass@localhost:5432/obix_db`

---

## 📡 API Workflow

1. **Register User**  
   `POST /auth/register`

2. **Login** (get JWT)  
   `POST /auth/login`

3. **Authorize Swagger**  
   Click **Authorize** on `/docs`, paste token.

4. **Create Patient**  
   `POST /patients`

5. **Add Readings**  
   `POST /patients/{id}/readings`

6. **Get Risk Score**  
   `GET /patients/{id}/risk`  
   - Includes rule-based risk  
   - Includes ML model risk if features are present

7. **Check ML Model**  
   `GET /ml/info`

8. **Health Checker**  
   `GET /health`

---

## 🧪 Running Tests

```bash
pip install pytest
pytest
```

Tests include:
- Rule-based risk logic
- Feature vector generation

---

## 📊 Logging

Logs are available in Docker console:

- Model load events  
- Risk computations  
- Feature values  
- Predictions

Example log:

```
INFO obix.ml_model: ONNX model loaded from /app/models/fetal_risk.onnx
DEBUG obix.risk: Features for patient_id=1: [158.3, 0.67, 12.5, 0.3, 3.0]
INFO obix.risk: Model predicted high risk with p=0.97
```

---

## 🧭 Future Enhancements

- Frontend (React/Next.js) dashboard (underprogress) 
- Stream realtime readings via WebSockets  
- Database migrations via Alembic  
- ONNX model versioning registry  
- Batch processing for score evaluation  
- Deployment to Kubernetes  

---

## 👤 Author

**Hassan Ahmad**

- LinkedIn: https://linkedin.com/in/hassansys  
- GitHub: https://github.com/hassansys2  
- Email: hassansys@gmail.com

---

> Feel free to fork, star, or use this project to learn more about healthcare AI and production-ready backend development!
