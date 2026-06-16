# AI Resume Screening System (ATS)

An enterprise-grade Applicant Tracking System (ATS) with automated AI resume parsing, semantic embedding-based candidate matching, and rich recruiter analytics dashboards.

Designed with **FastAPI** on the backend, **Next.js 15 App Router** on the frontend, and a Postgres database (withpgvector concepts handled natively).

---

## Architecture & System Flow

The system follows clean architecture principles, separating the API, service layers, and infrastructure/database repositories.

```mermaid
graph TD
    %% Frontend Components
    subgraph Frontend [Next.js Web Application]
        RecruiterUI[Recruiter Dashboard]
        CandidateUI[Candidate Dashboard]
        UploadZone[Resume Drag-and-Drop]
        ReactQuery[React Query Client]
    end

    %% Backend Layers
    subgraph Backend [FastAPI Service Layer]
        API[FastAPI Router v1]
        AuthSvc[Auth Service - JWT + RBAC]
        ResumeSvc[Resume Service]
        MatchingSvc[Matching & Scoring Engine]
        AnalyticsSvc[Dashboard Analytics Engine]
    end

    %% Data / AI Infrastructure
    subgraph Infrastructure [Data & AI Infrastructure]
        PG[(PostgreSQL Database)]
        RedisCache[(Redis Cache & Session Store)]
        SpaCy[spaCy NLP Parser]
        SentenceTransformers[Sentence Transformers - all-MiniLM-L6-v2]
    end

    %% Interactions
    RecruiterUI -->|Manage jobs/candidates| ReactQuery
    CandidateUI -->|View status & ATS suggestions| ReactQuery
    UploadZone -->|Upload PDF/DOCX| ReactQuery
    ReactQuery -->|JSON REST / multipart| API
    
    API --> AuthSvc
    API --> ResumeSvc
    API --> MatchingSvc
    API --> AnalyticsSvc
    
    ResumeSvc -->|Extract text| SpaCy
    ResumeSvc -->|Generate vectors| SentenceTransformers
    MatchingSvc -->|Calculate cosine similarity| SentenceTransformers
    
    AuthSvc --> RedisCache
    ResumeSvc --> PG
    MatchingSvc --> PG
    AnalyticsSvc --> PG
```

### Resume Pipeline Sequence
1. **Upload**: Candidate uploads a PDF or DOCX file.
2. **Text Extraction**: The system runs it through `pdfplumber` (PDF) or `python-docx` (Word).
3. **Information Extraction**: The spaCy NLP model parses entities (Full Name, Contact, Skills, Experience, Education).
4. **Vector Embedding**: The raw text and parsed metadata are encoded into 384-dimensional dense vectors using the `all-MiniLM-L6-v2` transformer model.
5. **Weighted Scoring**: Candidates are ranked using a weighted combination:
   - **Semantic Similarity** (40%): Cosine distance between resume embedding and job description embedding.
   - **Skill Alignment** (30%): Overlap between extracted candidate skills and required job skills.
   - **Experience Alignment** (20%): Match of total experience years and seniority level.
   - **Education Level** (10%): Match of highest educational degree.

---

## Tech Stack

### Backend
- **Core**: FastAPI (Python 3.12)
- **Database ORM**: SQLAlchemy 2.0 (Async/Await)
- **Migrations**: Alembic
- **Validation**: Pydantic v2
- **Auth**: JWT (Access + Refresh tokens) with Role-Based Access Control (RBAC)
- **Caching**: Redis
- **Testing**: Pytest

### AI & NLP Layer
- **Information Extraction**: spaCy (`en_core_web_sm`)
- **Semantic Representation**: Sentence Transformers (`all-MiniLM-L6-v2`)
- **Similarity Calculations**: scikit-learn & numpy

### Frontend
- **Framework**: Next.js 15 (App Router, TailwindCSS)
- **State Management**: React Query (TanStack Query v5)
- **Forms & Validation**: React Hook Form + Zod
- **Visualizations**: Recharts
- **Icons**: Lucide React
- **Toast Notifications**: Sonner

---

## Database Schema (ERD)

```mermaid
erDiagram
    users ||--o{ resumes : "uploads"
    users ||--o{ jobs : "creates"
    users ||--o{ applications : "submits"
    users ||--o{ recruiter_notes : "writes"
    users ||--o{ notifications : "receives"
    
    resumes ||--|| parsed_resume_data : "has"
    resumes ||--|| resume_embeddings : "has"
    resumes ||--o{ applications : "linked_in"
    
    jobs ||--|| job_embeddings : "has"
    jobs ||--o{ applications : "has"
    
    applications ||--|| rankings : "scored_by"
    applications ||--o{ recruiter_notes : "has"

    users {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        string role "candidate | recruiter | admin"
        boolean is_active
        boolean is_verified
        string avatar_url
        string phone
        string location
        string linkedin_url
        datetime last_login_at
        datetime created_at
        datetime updated_at
    }

    resumes {
        uuid id PK
        uuid user_id FK
        string file_name
        string file_path
        integer file_size
        string file_type "pdf | docx"
        boolean is_primary
        boolean is_parsed
        string parse_error
        string raw_text
        float ats_score
        datetime created_at
        datetime updated_at
    }

    parsed_resume_data {
        uuid id PK
        uuid resume_id FK
        string candidate_name
        string email
        string phone
        string location
        string linkedin_url
        string github_url
        string summary
        json skills "technical, soft, tools"
        json experience
        json education
        json certifications
        json projects
        json languages
        json awards
        float total_experience_years
        string highest_education_level
        float ats_score
        json ats_suggestions
        float completeness_score
        float keyword_density
        float readability_score
        string ai_summary
        datetime created_at
        datetime updated_at
    }

    resume_embeddings {
        uuid id PK
        uuid resume_id FK
        string model_name
        json embedding "array of floats"
        integer embedding_dim
        datetime created_at
        datetime updated_at
    }

    jobs {
        uuid id PK
        uuid recruiter_id FK
        string title
        string description
        string company
        string location
        string employment_type
        string experience_level
        float min_experience_years
        float max_experience_years
        integer salary_min
        integer salary_max
        string salary_currency
        boolean is_remote
        string status "draft | active | paused | closed"
        datetime deadline
        json required_skills
        json preferred_skills
        string required_education
        json keywords
        datetime created_at
        datetime updated_at
    }

    job_embeddings {
        uuid id PK
        uuid job_id FK
        string model_name
        json embedding
        integer embedding_dim
        datetime created_at
        datetime updated_at
    }

    applications {
        uuid id PK
        uuid job_id FK
        uuid candidate_id FK
        uuid resume_id FK
        string status "applied | reviewing | shortlisted | interview | offered | rejected | withdrawn"
        string cover_letter
        string candidate_note
        datetime created_at
        datetime updated_at
    }

    rankings {
        uuid id PK
        uuid application_id FK
        float overall_score
        float semantic_score
        float skill_score
        float experience_score
        float education_score
        json skill_matches
        json missing_skills
        string ai_summary
        integer rank_position
        boolean is_shortlisted
        datetime created_at
        datetime updated_at
    }

    recruiter_notes {
        uuid id PK
        uuid application_id FK
        uuid recruiter_id FK
        string content
        boolean is_private
        datetime created_at
        datetime updated_at
    }

    notifications {
        uuid id PK
        uuid user_id FK
        string title
        string message
        string notification_type
        boolean is_read
        json metadata
        string action_url
        datetime created_at
        datetime updated_at
    }
```

---

## Local Setup & Development

### System Requirements
- Node.js v18+ & npm
- Python 3.12
- PostgreSQL (with pgvector extensions optional, stored as arrays natively here)
- Redis Server

### 1. Backend Setup
1. Navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Create and activate a python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Download the spaCy NLP English model:
   ```bash
   python -m spacy download en_core_web_sm
   ```
5. Configure environment variables in `.env` (copy from `../.env.example` or customize variables):
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/resume_screener
   REDIS_URL=redis://localhost:6379/0
   ENVIRONMENT=development
   DEBUG=true
   ```
6. Run migrations & start FastAPI server:
   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

### 2. Frontend Setup
1. Navigate to the frontend folder:
   ```bash
   cd ../frontend
   ```
2. Install package dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
4. Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Docker Stack Execution

The application is fully containerized. A single Docker Compose command spins up the database, cache, backend server, migrations runner, and frontend client.

### Run everything in production mode
```bash
docker compose up --build -d
```

### Apply database schemas & seed mock data
The project includes automated setup profiles:
```bash
# Run migrations (one-shot)
docker compose --profile migrate up --build

# Populate with mock candidates, recruiters, and jobs (one-shot)
docker compose --profile seed up --build
```

### Credentials created by seed script
- **Admin**: `admin@resumescreener.ai` / `Admin@12345`
- **Recruiter**: `sarah.recruiter@techcorp.com` / `Recruiter@12345`
- **Candidate**: `alex.candidate@email.com` / `Candidate@12345`

---

## Verification & Testing

### Running backend tests
Execute unit and endpoint tests using Pytest:
```bash
cd backend
pytest tests/ -v
```

### Running frontend lint check
Compile and build code checks:
```bash
cd frontend
npm run lint
npm run build
```
