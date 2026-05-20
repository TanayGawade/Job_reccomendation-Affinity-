# Job Recommendation AI Engine

This project is an AI-powered job recommendation system that intelligently matches candidates (resumes) to job opportunities (projects) based on skills, experience, and other relevant criteria. The service operates as a FastAPI application with background processing capabilities.

## 1. Overview of Logic

The recommendation engine works asynchronously to parse inputs and calculate compatibility:

1. **Ingestion:** Resumes and projects are either ingested via HTTP REST APIs (FastAPI) or consumed asynchronously through an AWS SQS queue.
2. **Parsing:** When a resume or project ID is received, the system queries the source database (MongoDB) to retrieve the raw document. It uses OpenAI and custom parsing logic (`parsers/`) to extract standard features like `majors`, `experience`, `skills`, etc.
3. **Compatibility Calculation:** The parsed features are fed into a machine learning pipeline (`pipeline.py`) and scored against a pre-trained ML model (`objects/model.pkl`). 
4. **Storage:** The calculated compatibility scores between candidate resumes and job projects are saved to a PostgreSQL database (`compatibilities` table). These scores denote the percentage match (0-100) between the candidate and the job.

## 2. Environment Variables

To run this project properly, you must configure the following environment variables. Create a `.env` file in the root directory:

```env
# ==========================================
# Application Configuration
# ==========================================
# Identifies the client configuration to load from config.yaml (e.g. uniandes)
CLIENT=uniandes
# A custom secret key you define to secure your FastAPI endpoints
API_KEY=your_super_secret_api_key
# A comma-separated list of allowed origins for CORS
FRONTEND_ORIGINS=http://localhost:3000

# ==========================================
# External Services / AI
# ==========================================
# Required by AI parsers (Langchain/OpenAI) to process resumes and projects
OPENAI_API_KEY=sk-your-openai-api-key
# Required implicitly by boto3 to connect to SQS
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key

# ==========================================
# PostgreSQL Database Credentials
# ==========================================
POSTGRES_HOST=localhost
POSTGRES_DATABASE_NAME=your_postgres_db_name
POSTGRES_USER=your_postgres_user
POSTGRES_PASSWORD=your_postgres_password

# ==========================================
# MongoDB Connection Strings
# ==========================================
# URI for the primary/put operations database (the "ai" database)
PUT_MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/ai_db
# URI for the legacy/read operations database (the "app" database)
READ_MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/app_db
```

## 3. Installation & Running Locally

You can run this service using Docker (recommended) or natively with Python.

### Option A: Using Docker (Recommended)
Docker will automatically spin up the web API and background worker scheduler for you.

1. Ensure Docker is installed on your machine.
2. Build and start the containers:
   ```bash
   docker compose up --build
   ```

### Option B: Native Python
1. Ensure you have Python 3.10+ installed.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the FastAPI server (running on port 8000):
   ```bash
   uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```
4. *Optional:* If you want background tasks to execute, open a new terminal window and run:
   ```bash
   python scheduler_worker.py
   ```

## 4. API Endpoints

Once the application is running, the interactive Swagger documentation is available at:
`http://localhost:8000/api/docs`

### Authentication
All endpoints (except `/api/health`) require an API key to be passed in the headers:
*   **Header Key:** `X-API-Key`
*   **Header Value:** `<YOUR_API_KEY>`

### Example Request: Create / Parse Resume

When you tell the system a new resume exists, it fetches the resume from MongoDB, parses it, and automatically calculates and stores its compatibility with existing active jobs.

**Endpoint:** `POST /api/resume`
**Headers:**
```
Content-Type: application/json
X-API-Key: your_super_secret_api_key
```

**Request Body:**
The system only needs the MongoDB ObjectId string of the resume.
```json
{
  "id": "647f89b123456789abcde123"
}
```

**cURL Example:**
```bash
curl -X 'POST' \
  'http://localhost:8000/api/resume' \
  -H 'accept: application/json' \
  -H 'X-API-Key: your_super_secret_api_key' \
  -H 'Content-Type: application/json' \
  -d '{
  "id": "647f89b123456789abcde123"
}'
```

**Successful Response:**
```json
{
  "message": "Created resume with id 647f89b123456789abcde123"
}
```

### Example Request: Get Affinity Scores (Recommendations)

To fetch the best matching jobs for a specific resume (or best candidates for a specific project), you can use the affinity endpoint. It dynamically queries the pre-calculated recommendations and returns them sorted by percentage match (descending).

**Endpoint:** `GET /api/affinity/{entity_type}/{entity_id}`
*(Note: `entity_type` must be either `resume` or `project`)*

**Headers:**
```
X-API-Key: your_super_secret_api_key
```

**cURL Example (Get Jobs for Resume):**
```bash
curl -X 'GET' \
  'http://localhost:8000/api/affinity/resume/647f89b123456789abcde123' \
  -H 'accept: application/json' \
  -H 'X-API-Key: your_super_secret_api_key'
```

**Successful Response:**
```json
{
  "entity_id": "647f89b123456789abcde123",
  "entity_type": "resume",
  "scores": {
    "647f89c987654321fedcba32": 95.5,
    "647f89c987654321fedcb000": 82.1,
    "647f89c987654321fedcb111": 45.0
  }
}
```
