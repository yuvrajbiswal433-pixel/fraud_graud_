# FraudGuard – Credit Card Fraud Detection

An end-to-end machine learning application that detects potentially fraudulent financial transactions using the IEEE-CIS Fraud Detection dataset.

## Overview

FraudGuard uses machine learning to classify transactions as legitimate or potentially fraudulent. It combines a trained ML pipeline with a FastAPI backend and Streamlit frontend.

## Tech Stack

- **Language:** Python
- **Machine Learning:** Scikit-learn, XGBoost, SMOTE
- **Backend:** FastAPI
- **Frontend:** Streamlit
- **Deployment:** Docker, Docker Compose

## Project Structure

```text
IEEE_FRAUD_DETECTION/
├── screenshots/
│   └── fraud_guard.png
├── app.py
├── frontend_2.py
├── preprocessing.py
├── fraud_pipeline.pkl
├── features.json
├── config.json
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## Features

- Transaction fraud prediction.
- Custom preprocessing pipeline.
- Machine learning classification using XGBoost.
- REST API built with FastAPI.
- Interactive Streamlit frontend.
- Docker-based application setup.

## Application Screenshot

![FraudGuard Dashboard](./screenshots/fraud_guard.png)

## Run Locally with Docker

### Clone the repository

```bash
git clone https://github.com/yuvrajbiswal433-pixel/fraud_graud_.git
cd fraud_graud_
```

### Build and start the application

```bash
docker compose up --build
```

### Access the application

- **Frontend:** http://localhost:8501
- **API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs

## Model Evaluation

Add your verified model evaluation metrics here:

- ROC-AUC:
- PR-AUC:
- Precision:
- Recall:
- F1-score:

## Author

**Yuvraj Biswal**

[GitHub Profile](https://github.com/yuvrajbiswal433-pixel)