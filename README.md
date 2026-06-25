### File 13/13: `README.md`

````markdown
# AI-Powered Enterprise Assistant API

This repository contains a production-ready, clean-architecture implementation of an AI-Powered Enterprise Assistant using FastAPI, LangChain, and LangGraph. The assistant acts as an autonomous agent using a ReAct (Reasoning and Action) architecture pattern to look up corporate employee statistics and securely generate IT support tickets via a mock file-based database persistence layer.

---

## Architecture Topology

The solution strictly enforces a decoupled, one-directional Clean Architecture design pattern to prevent layer leaks and ensure maintainability:

```text
    FastAPI (Delivery Tier: app.py)
               │
               ▼
    Agent Service (Business Logic: agent.py)
               │
               ▼
    LangGraph ReAct Agent (Orchestration: graph.py)
               │
               ▼
    LLM Context Factory (Integration Layer: llm.py)
         ├── AWS Bedrock Converse Method
         └── OpenAI / Ollama Compatibility
               │
               ▼
    Functional Tools Layer (Domain Capabilities: tools.py)
         ├── employee_lookup(employee_name)
         └── create_ticket(issue)
               │
               ▼
    Persistence Tier (Thread-Safe Data Operations: database.py)
         ├── data/employees.json
         └── data/tickets.json
```
````

---

## Prerequisites

- **Python 3.12+** installed on your host system.
- AWS Credentials configured with Bedrock Converse access (if using AWS Bedrock), or an OpenAI-compatible API Token.

---

## Installation & Setup

1. **Clone or Navigate to the Directory:**

```bash
cd enterprise_assistant

```

2. **Create a Virtual Environment:**

```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate

```

3. **Install Dependencies:**

```bash
pip install --upgrade pip
pip install -r requirements.txt

```

4. **Environment Variables Configuration:**
   Copy the example environment file and populate it with your specific infrastructure values:

```bash
cp .env.example .env

```

Open your newly created `.env` file and configure the target provider. For example, to run with **AWS Bedrock Converse**:

```env
LOG_LEVEL=INFO
MODEL_PROVIDER=bedrock_converse
MODEL_NAME=meta.llama3-70b-instruct-v1:0
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_DEFAULT_REGION=us-east-1

```

---

## Running the Application Server

Start the application with Uvicorn utilizing hot-reloading for local validation:

```bash
uvicorn app:app --reload

```

Output indicators will confirm successful instantiation of the checkpointers, data managers, and web engine endpoints:

```text
INFO:     Started server process [28412]
INFO:     Waiting for application startup.
2026-06-24 11:28:00 [INFO] llm: LLM Layer: Initializing model connection. Provider: 'bedrock_converse' | Model: 'meta.llama3-70b-instruct-v1:0'
2026-06-24 11:28:01 [INFO] graph: Successfully compiled the operational ReAct agent state graph.
INFO:     Application startup complete.
INFO:     Uvicorn running on [http://127.0.0.1:8000](http://127.0.0.1:8000) (Press CTRL+C to quit)

```

---

## Interactive Documentation (Swagger UI)

Once running, navigate to the following uniform resource identifiers in your browser to inspect or test capabilities interactively:

- **Swagger UI Dashboard:** [http://127.0.0.1:8000/docs](https://www.google.com/search?q=http://127.0.0.1:8000/docs)
- **ReDoc Alternative:** [http://127.0.0.1:8000/redoc](https://www.google.com/search?q=http://127.0.0.1:8000/redoc)

---

## Example API Execution Invocations

### 1. Health Status Probe Check

```bash
curl -X 'GET' '[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)' -H 'accept: application/json'

```

**Response JSON:**

```json
{
  "status": "healthy",
  "provider": "bedrock_converse",
  "model": "meta.llama3-70b-instruct-v1:0"
}
```

### 2. Employee Profile Lookup Query (Triggers `employee_lookup`)

```bash
curl -X 'POST' '[http://127.0.0.1:8000/ask](http://127.0.0.1:8000/ask)' \
     -H 'Content-Type: application/json' \
     -d '{
  "question": "Can you check how many vacation days Alice Smith has left?",
  "thread_id": "hr-session-001"
}'

```

**Response JSON:**

```json
{
  "answer": "Alice Smith has 15 days of remaining leave balance left in her account.",
  "action": "Sequence verified: Tool Call Target [employee_lookup] -> Executed tool database transaction [employee_lookup]",
  "success": true
}
```

### 3. IT Support Ticket Logging Request (Triggers `create_ticket`)

```bash
curl -X 'POST' '[http://127.0.0.1:8000/ask](http://127.0.0.1:8000/ask)' \
     -H 'Content-Type: application/json' \
     -d '{
  "question": "My corporate laptop screen keeps flashing and I cannot access corporate Slack. Please file a high priority ticket.",
  "thread_id": "it-session-002"
}'

```

**Response JSON:**

```json
{
  "answer": "I have successfully logged an IT support ticket for your laptop display and Slack access issue. Your Ticket ID is TIC-E59B34A1 and its status is currently Open.",
  "action": "Sequence verified: Tool Call Target [create_ticket] -> Executed tool database transaction [create_ticket]",
  "success": true
}
```

### 4. Contextual Follow-Up (Validating LangGraph State Persistence Memory)

Using the same `thread_id` from the previous IT request:

```bash
curl -X 'POST' '[http://127.0.0.1:8000/ask](http://127.0.0.1:8000/ask)' \
     -H 'Content-Type: application/json' \
     -d '{
  "question": "What was the ID of the ticket we just created again?",
  "thread_id": "it-session-002"
}'

```

**Response JSON:**

```json
{
  "answer": "The ID of the ticket we just created for your laptop issue is TIC-E59B34A1.",
  "action": "Direct LLM Synthesis (No explicit external database tool required)",
  "success": true
}
```

---

## Future Architecture Roadmap Improvements

1. **Distributed Memory Persistence Checkpointer:** Upgrade LangGraph's local `MemorySaver` to the production-grade `LangGraph Postgres Checkpointer` or an external Redis configuration cluster to maintain state persistence across horizontal service scaling.
2. **Production Database Engines:** Swap out the file-based JSON data adapters with an ORM manager like SQLAlchemy connecting to a secure PostgreSQL cluster.
3. **Enterprise Authentication and Access Controls:** Incorporate FastAPI Security OAuth2 framework using JWT tokens to secure internal service routes and pass validated employee identity headers natively down to tools.
4. **Agentic Continuous Evaluation (LLM-as-a-Judge):** Introduce automated runtime evaluation metrics trackers (e.g., via LangSmith or Ragas) to audit tool calling parameters, mitigate hallucinations, and log accuracy distributions.

```

---

All project files have been completely generated and are ready for implementation in your environment. You can now execute the application directly by standardizing your workspace based on the components provided.

```
