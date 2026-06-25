"""Self-Contained Enterprise Assistant Application.

This file integrates configuration, database layers, tools, the LangGraph 
orchestration loop, and the FastAPI API routing tier into a single, highly 
maintainable file optimized for lightning-fast deployment.
"""

import os
import json
import uuid
import time
import logging
import sys
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Modern LangChain & LangGraph Integrations
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent


# =====================================================================
# 1. System Configuration Tier
# =====================================================================
class Settings(BaseSettings):
    """Application infrastructure configurations."""
    # Let Pydantic handle the environment variables directly, do not use os.getenv() here
    AWS_DEFAULT_REGION: str = "ap-south-1"
    MODEL_NAME: str = "arn:aws:bedrock:ap-south-1:281615084825:inference-profile/global.anthropic.claude-sonnet-4-6"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

# Setup standard system log handlers
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("enterprise_assistant")


# =====================================================================
# 2. Database Persistence Initialization Tier
# =====================================================================
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
EMPLOYEES_FILE = os.path.join(DATA_DIR, "employees.json")
TICKETS_FILE = os.path.join(DATA_DIR, "tickets.json")

# Safely establish data baselines to prevent read exceptions
if not os.path.exists(EMPLOYEES_FILE):
    default_employees = [
        {"name": "Alice Smith", "department": "Engineering", "email": "alice.smith@enterprise.com", "leave_balance": 15},
        {"name": "Bob Jones", "department": "Human Resources", "email": "bob.jones@enterprise.com", "leave_balance": 22},
        {"name": "Charlie Brown", "department": "Finance", "email": "charlie.brown@enterprise.com", "leave_balance": 8},
        {"name": "Diana Prince", "department": "IT Support", "email": "diana.prince@enterprise.com", "leave_balance": 14}
    ]
    with open(EMPLOYEES_FILE, "w", encoding="utf-8") as f:
        json.dump(default_employees, f, indent=4)

if not os.path.exists(TICKETS_FILE):
    with open(TICKETS_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, indent=4)


# =====================================================================
# 3. LangChain Business Tools Definition Tier
# =====================================================================
@tool
def employee_lookup(employee_name: str) -> str:
    """Look up an employee's professional profile details (department, email, leave balance) by name."""
    logger.info(f"Tool Execution: employee_lookup triggered for query target '{employee_name}'")
    try:
        if not os.path.exists(EMPLOYEES_FILE):
            return "Error: Employee database storage file is unavailable."

        with open(EMPLOYEES_FILE, "r", encoding="utf-8") as f:
            employees = json.load(f)
        
        target = employee_name.strip().lower()
        matches = [emp for emp in employees if target in emp["name"].lower()]
        
        if not matches:
            return f"Error: No employee record found matching the name '{employee_name}'."
        
        if len(matches) > 1:
            res_list = [f"Name: {e['name']} | Dept: {e['department']} | Leave: {e['leave_balance']} days" for e in matches]
            return "Multiple matches discovered:\n" + "\n".join(res_list)
        
        emp = matches[0]
        return (
            f"Employee Record Found:\n"
            f"- Name: {emp['name']}\n"
            f"- Department: {emp['department']}\n"
            f"- Email: {emp['email']}\n"
            f"- Leave Balance: {emp['leave_balance']} days"
        )
    except json.JSONDecodeError:
        logger.error("JSON corruption state discovered in employee database file.")
        return "Error: Employee database storage is corrupted."
    except Exception as e:
        logger.error(f"Unexpected tool failure within employee_lookup: {e}", exc_info=True)
        return f"Error executing lookup transaction: {str(e)}"


@tool
def create_ticket(issue: str) -> str:
    """Create a new corporate IT support ticket for a technical problem or request."""
    logger.info("Tool Execution: create_ticket triggered.")
    try:
        ticket_id = f"TIC-{uuid.uuid4().hex[:8].upper()}"
        created_time = datetime.utcnow().isoformat() + "Z"
        
        new_ticket = {
            "ticket_id": ticket_id,
            "issue": issue.strip(),
            "status": "Open",
            "created_time": created_time
        }
        
        tickets_list = []
        if os.path.exists(TICKETS_FILE):
            try:
                with open(TICKETS_FILE, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        tickets_list = json.loads(content)
            except json.JSONDecodeError:
                logger.warning("Tickets tracking file corrupted. Instantiating fresh log sequence.")

        tickets_list.append(new_ticket)
        
        with open(TICKETS_FILE, "w", encoding="utf-8") as f:
            json.dump(tickets_list, f, indent=4)
            
        return (
            f"IT Ticket Created Successfully:\n"
            f"- Ticket ID: {ticket_id}\n"
            f"- Status: Open\n"
            f"- Created Time: {created_time}"
        )
    except Exception as e:
        logger.error(f"Unexpected tool failure within create_ticket: {e}", exc_info=True)
        return f"Error writing technical ticket to database: {str(e)}"

# Complete capability registration matrix
all_business_tools = [employee_lookup, create_ticket]


# =====================================================================
# 4. LangGraph Agent Core Framework Tier
# =====================================================================
try:
    import boto3
    import urllib3
    
    # Suppress verbose urllib3 warnings that appear when SSL is disabled
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # ⚠️ HARDCODING region and model here to completely bypass your .env file
    # This guarantees AWS receives the exact, correct formatting.
    bedrock_client = boto3.client(
        "bedrock-runtime", 
        region_name="ap-south-1", # Using your target region
        verify=False
    )

    # Initialize the AWS Bedrock interface passing the custom unverified client
    llm = init_chat_model(
        model="arn:aws:bedrock:ap-south-1:281615084825:inference-profile/global.anthropic.claude-sonnet-4-6", # Using your Inference Profile ARN
        model_provider="bedrock_converse",
        provider="anthropic", # <--- ADDED THIS LINE: Required by LangChain when using ARNs
        client=bedrock_client
    )
    
    AGENT_SYSTEM_PROMPT = (
        "You are an elite, highly professional internal Enterprise Assistant.\n"
        "1. Use 'employee_lookup' exclusively for checking staff details or paid-time-off metrics.\n"
        "2. Use 'create_ticket' exclusively when tech problems are stated or a ticket is requested.\n"
        "3. Provide brief, polite answers backed up strictly by tool validation outputs."
    )
    
    # Stateful checkpointer tracking context history across request threads
    memory_checkpointer = MemorySaver()
    
    # We bypass the system prompt kwarg bug entirely by passing it dynamically below
    agent_graph = create_react_agent(
        model=llm,
        tools=all_business_tools,
        checkpointer=memory_checkpointer
    )
    logger.info("LangGraph Core ReAct state topology bound and compiled cleanly.")
except Exception as init_err:
    logger.critical(f"Fatal platform initialization failure building Agent Graph: {init_err}", exc_info=True)
    raise RuntimeError(f"Core runtime setup failure: {init_err}")


# =====================================================================
# 5. Presentation API Tier (FastAPI Framework Delivery)
# =====================================================================
app = FastAPI(
    title="Simplified Enterprise Assistant API",
    description="Streamlined FastAPI service interacting via AWS Bedrock Converse and LangGraph.",
    version="1.1.0"
)

class AskRequest(BaseModel):
    """Client request parsing payload model."""
    question: str = Field(..., description="The query for the enterprise assistant.")
    thread_id: Optional[str] = Field(default="default-thread", description="Unique conversation session tracking ID.")

    @field_validator("question")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("The 'question' input field cannot be blank or contain only whitespace.")
        return value.strip()

class AskResponse(BaseModel):
    """Standard execution response structure."""
    answer: str
    action: str
    success: bool

class HealthResponse(BaseModel):
    """System health validation verification metadata."""
    status: str
    model: str


@app.get("/health", response_model=HealthResponse, tags=["Diagnostics"])
async def service_health_check() -> HealthResponse:
    """Returns application wellness and engine model definitions."""
    return HealthResponse(status="healthy", model=settings.MODEL_NAME)


@app.post("/ask", response_model=AskResponse, tags=["Core Integration Layer"])
async def ask_enterprise_assistant(payload: AskRequest) -> AskResponse:
    """Accepts corporate workspace input inquiries, runs them through the LangGraph agent,

    and returns the resulting text and action execution trace logs.
    """
    start_timer = time.perf_counter()
    logger.info(f"Inbound API Query on Thread Sequence '{payload.thread_id}'")
    
    try:
        # Wrap configurations pointing to conversation session milestones
        config = {"configurable": {"thread_id": payload.thread_id}}
        
        # Cross-version safe system prompt injection logic
        current_state = agent_graph.get_state(config)
        if not current_state.values.get("messages"):
            # New thread: seed with system instruction and user question
            inputs = {
                "messages": [
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": payload.question}
                ]
            }
        else:
            # Existing thread: just append the user question
            inputs = {"messages": [{"role": "user", "content": payload.question}]}
        
        # Invoke LangGraph Engine State Machine
        output_state = agent_graph.invoke(inputs, config=config)
        latency = time.perf_counter() - start_timer
        logger.info(f"LLM state machine operation completed successfully in {latency:.4f} seconds.")
        
        messages = output_state.get("messages", [])
        if not messages:
            raise RuntimeError("The processing graph failed to append output dialogue structures.")
            
        final_message = messages[-1]
        answer_text = final_message.content if hasattr(final_message, "content") else str(final_message)
        
        # Trace active call records throughout the historical runtime chain
        action_history = []
        for msg in messages:
            if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
                for tc in msg.tool_calls:
                    action_history.append(f"Tool Call [{tc.get('name')}]")
            elif isinstance(msg, ToolMessage):
                action_history.append(f"Database Transaction Completed [{getattr(msg, 'name', 'unknown')}]")
                
        action_summary = " -> ".join(action_history) if action_history else "Direct LLM Synthesis"
        
        return AskResponse(
            answer=answer_text,
            action=action_summary,
            success=True
        )
        
    except ValueError as val_err:
        logger.warning(f"Validation failure intercepted during request resolution: {val_err}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))
        
    except Exception as internal_err:
        logger.error(f"System execution failure within POST /ask route: {internal_err}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An infrastructure execution fault occurred: {str(internal_err)}"
        )