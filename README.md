# AI-Powered Enterprise Assistant - Assessment & Demo Guide

## 1. Executive Summary

This project is a production-ready, AI-powered Enterprise Assistant designed to automate internal corporate operations. It is built using **FastAPI** for high-performance API delivery, **LangChain/LangGraph** for autonomous agentic routing, and **AWS Bedrock** (Claude 3.5 Sonnet / Claude 3 Sonnet) for state-of-the-art natural language reasoning.

The application utilizes a **ReAct (Reasoning and Action)** architecture, allowing the AI to autonomously decide when to look up employee data or create IT support tickets, maintaining conversational memory across distinct user threads.

---

## 2. Architecture & Request Workflow (How it Works)

When explaining the workflow during your demo, you can describe the data lifecycle as follows:

1. **Inbound Request:** The user submits a natural language query and a `thread_id` to the FastAPI `/ask` endpoint.
2. **Validation:** Pydantic strictly validates the request payload, rejecting empty strings.
3. **State Initialization:** The system retrieves the conversation history linked to the `thread_id` from the LangGraph `MemorySaver`. If it's a new thread, it injects the Master System Prompt.
4. **Agentic Loop (ReAct):**
   - The LLM analyzes the prompt.
   - If it needs data, it halts generation and emits a **Tool Call** (e.g., `employee_lookup`).
   - The Python backend executes the requested tool against the JSON database.
   - The tool's output is fed back to the LLM.
5. **Final Synthesis:** The LLM synthesizes a final, professional response based on the tool data.
6. **Outbound Response:** FastAPI returns the text answer, a traced sequence of actions, and a success boolean.

---

## 3. Live Demo Walkthrough Steps

_Use these steps to demonstrate the application via the Swagger UI (`http://127.0.0.1:8000/docs`)._

### Step 1: Diagnostics

- **Action:** Execute the `GET /health` endpoint.
- **Talking Point:** "First, we verify system health. This endpoint instantly confirms that our application is active and successfully bound to the AWS Bedrock Inference Profile."

### Step 2: Read Operation (Employee Lookup)

- **Action:** Execute `POST /ask` with: `{"question": "How many leave days does Alice Smith have?", "thread_id": "demo-1"}`
- **Talking Point:** "Notice the action trace in the response. The LLM didn't just guess; it recognized the intent, invoked the `employee_lookup` tool, queried our JSON database, and returned the exact leave balance of 15 days."

### Step 3: Write Operation (Ticket Creation)

- **Action:** Execute `POST /ask` with: `{"question": "My laptop screen is broken, please create an IT ticket.", "thread_id": "demo-2"}`
- **Talking Point:** "Here, the agent switches contexts. It understands this is a technical fault and dynamically triggers the `create_ticket` tool, generating a UUID and saving it to our persistence layer, returning the specific Ticket ID."

### Step 4: Stateful Memory Validation

- **Action:** Execute `POST /ask` with: `{"question": "What was the ID of the ticket we just created?", "thread_id": "demo-2"}`
- **Talking Point:** "Because we passed the same `thread_id`, the LangGraph `MemorySaver` provides the LLM with the exact context of our previous interaction. It answers perfectly without needing to call the database again."

---

## 4. Code Module Breakdown (For Code Review)

_Use this section to explain the inner workings of `app.py`._

### Tier 1: System Configuration

**Implementation:** Utilizes `pydantic_settings`.
**Explanation:** "We use Pydantic to strictly define our infrastructure requirements. This tier loads environment variables and sets defaults. We deliberately isolated AWS configuration here, establishing variables like the Target Region and the specific AWS Bedrock ARN (Amazon Resource Name) for our chosen Claude model."

### Tier 2: Database Persistence

**Implementation:** Local file system with `os` and `json`.
**Explanation:** "To simulate a production database without the overhead of standing up PostgreSQL, this tier intercepts startup to ensure `employees.json` and `tickets.json` exist. If they don't, it seeds the employee database with default mock records. This ensures the app is completely self-contained and failsafe."

### Tier 3: LangChain Business Tools

**Implementation:** Two python functions wrapped in the LangChain `@tool` decorator.
**Explanation:** "This is the functional domain of the assistant. We have two tools:

1. `employee_lookup`: A read-only tool that parses the JSON array to find substrings matching an employee's name.
2. `create_ticket`: A write-enabled tool that generates a unique UUID, appends an 'Open' ticket to the JSON array, and simulates a ticketing system.

Both tools include comprehensive `try/except` blocks so that if a file corrupts, the LLM receives a graceful error string rather than crashing the API."

### Tier 4: LangGraph Agent Core Framework

**Implementation:** `boto3`, `create_react_agent`, `MemorySaver`.
**Explanation:** "This is the brain of the application.

- **SSL/Proxy Bypass:** We instantiate a custom `boto3` client with `verify=False` and pass it to LangChain. This demonstrates enterprise-readiness by gracefully handling corporate network proxies that intercept SSL certificates.
- **Agent Creation:** We bind the AWS Bedrock LLM, our custom tools, and a `MemorySaver` checkpointer to a ReAct agent graph.
- **Model Provider Mapping:** Because we are using an explicit ARN for cross-region inference, we explicitly define `provider="anthropic"` so LangChain knows exactly how to format the prompt payloads."

### Tier 5: Presentation API (FastAPI)

**Implementation:** FastAPI, Pydantic Models (`AskRequest`, `AskResponse`).
**Explanation:** "The outermost layer. We define strict HTTP contracts using Pydantic.

- Inside the `/ask` route, we measure execution latency.
- **System Prompt Injection:** To guarantee cross-version compatibility with different LangGraph package versions, we dynamically inject the `AGENT_SYSTEM_PROMPT` into the state message array only when a new thread is detected.
- **Action Tracing:** After the graph executes, we iterate through the message history to extract `AIMessage` tool calls and `ToolMessage` database resolutions. We format this into an `action` string so the frontend user can transparently see exactly what the AI did under the hood."
