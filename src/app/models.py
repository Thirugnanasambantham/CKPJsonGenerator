"""Pydantic models: internal normalized form and CKP file format (github.com/karuppusamym/ckp_file)."""

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Internal normalized event (from CSV/Epiplex)
# ---------------------------------------------------------------------------


class NormalizedEvent(BaseModel):
    """Normalized event from source data."""

    timestamp: str
    environment: Literal["web", "desktop"]
    application: str
    window_or_url: str
    action: str
    target: str
    target_type: Optional[str] = None
    value: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class EventGroup(BaseModel):
    """Group of consecutive events in the same app/context, with classification and scoring."""

    group_id: int
    application: str
    environment: str
    classification: Literal["process", "support", "ignore"]
    events: List[NormalizedEvent]
    confidence_score: float = 0.0
    recommended_action: Literal["include", "review", "ignore"] = "review"


# ---------------------------------------------------------------------------
# CKP file format (schema-aligned with ckp_file repo)
# ---------------------------------------------------------------------------

# Step: CKP step inside a sequence node (step_id string, target string selector)
CKPStepAgent = Literal["WEB", "DESKTOP", "LLMAgent", "EMAIL", "API", "DATABASE", "MasterAgent"]
CKPNodeType = Literal[
    "sequence", "logic", "loop", "parallel", "processing", "verification",
    "llm_action", "terminate", "sop", "subflow", "human_approval", "transform",
]


class CKPStep(BaseModel):
    """Single step in a CKP sequence node. Matches ckp_file step shape. Target may be selector string or dict with identifier/type."""

    step_id: str
    platform: Literal["web", "desktop"]
    action: str
    target: Optional[str | dict[str, Any]] = None
    value: Optional[Any] = None
    wait_ms: Optional[int] = None
    wait_after_ms: Optional[int] = None
    duration_ms: Optional[int] = None
    timeout_ms: Optional[int] = None
    title: Optional[str] = None
    text: Optional[str] = None
    keys: Optional[list[str]] = None
    file_path: Optional[str] = None
    sheet_name: Optional[str] = None
    output_variable: Optional[str] = None
    url: Optional[str] = None
    method: Optional[str] = None
    body: Optional[Any] = None
    headers: Optional[dict[str, str]] = Field(default_factory=dict)
    parameters: Optional[dict[str, Any]] = Field(default_factory=dict)
    connection_string: Optional[str] = None
    query: Optional[str] = None
    retry_on_failure: Optional[bool] = None
    screenshot_on_complete: Optional[bool] = None


class CKPTrigger(BaseModel):
    """CKP trigger config."""

    type: Literal["manual", "scheduled", "webhook", "event", "file_watch"] = "manual"
    schedule: Optional[str] = None
    webhook_config: dict = Field(default_factory=dict)
    event_config: dict = Field(default_factory=dict)
    file_watch_config: dict = Field(default_factory=dict)


class CKPApplicability(BaseModel):
    """CKP applicability (application_names, account_types, channel)."""

    application_names: list[str] = Field(default_factory=list)
    account_types: list[str] = Field(default_factory=list)
    channel: list[str] = Field(default_factory=list)


class CKPRetrievalMetadata(BaseModel):
    """CKP retrieval_metadata."""

    primary_intents: list[str] = Field(default_factory=list)
    negative_intents: list[str] = Field(default_factory=list)
    business_domain: Optional[Literal["finance", "hr", "it", "ops"]] = None
    applicability: CKPApplicability = Field(default_factory=CKPApplicability)
    keywords: list[str] = Field(default_factory=list)


class CKPGlobalConfig(BaseModel):
    """CKP global_config."""

    screenshot_on_fail: bool = True
    max_retries: int = 3
    retry_delay_ms: Optional[int] = None
    timeout_ms: int = 300000
    on_failure: Optional[str] = None
    logging_level: Optional[Literal["DEBUG", "INFO", "WARNING", "ERROR"]] = None
    telemetry_enabled: Optional[bool] = None
    checkpoint_strategy: Optional[str] = None
    checkpoint_storage: Optional[str] = None
    resume_on_failure: Optional[bool] = None
    execution_mode: Optional[str] = None
    rate_limiting: dict = Field(default_factory=dict)
    secrets_config: dict = Field(default_factory=dict)
    audit_config: dict = Field(default_factory=dict)


class CKPVariablesSchema(BaseModel):
    """CKP variables_schema (required and optional variable definitions)."""

    required: dict[str, Any] = Field(default_factory=dict)
    optional: dict[str, Any] = Field(default_factory=dict)


# Sequence node payload (steps + optional validations/error_handlers)
class CKPSequenceContent(BaseModel):
    """Content for node type 'sequence'."""

    steps: list[CKPStep] = Field(default_factory=list)
    validations: list[dict[str, Any]] = Field(default_factory=list)
    error_handlers: list[dict[str, Any]] = Field(default_factory=list)


class CKPNodeDefinition(BaseModel):
    """CKP node definition in workflow_graph.nodes."""

    agent: Optional[CKPStepAgent] = None
    type: CKPNodeType
    description: Optional[str] = None
    inputs: Optional[dict[str, Any]] = None
    outputs: Optional[dict[str, Any]] = None
    next_node: Optional[str] = None
    is_checkpoint: Optional[bool] = None
    sla: Optional[dict[str, Any]] = None
    telemetry: Optional[dict[str, Any]] = None
    # Sequence-specific
    steps: list[CKPStep] = Field(default_factory=list)
    validations: list[dict[str, Any]] = Field(default_factory=list)
    error_handlers: list[dict[str, Any]] = Field(default_factory=list)
    # Logic
    rules: Optional[list[dict[str, Any]]] = None
    default_next_node: Optional[str] = None
    # Loop
    iterator: Optional[str] = None
    iterator_variable: Optional[str] = None
    body_node: Optional[str] = None
    # Terminate
    status: Optional[Literal["success", "failed"]] = None
    cleanup_actions: Optional[list[dict[str, Any]]] = None
    error_actions: Optional[list[dict[str, Any]]] = None
    final_audit_log: Optional[dict[str, Any]] = None
    # Extra for other node types
    extra: dict[str, Any] = Field(default_factory=dict)


class CKPWorkflowGraph(BaseModel):
    """CKP workflow_graph (start_node + nodes)."""

    start_node: str
    nodes: dict[str, CKPNodeDefinition] = Field(default_factory=dict)


class CKPProvenance(BaseModel):
    """CKP provenance."""

    compiled_on: str = ""
    compiler_agent_version: str = ""
    human_reviewer: Optional[str] = None
    sources: list[dict[str, Any]] = Field(default_factory=list)


class CKPDocument(BaseModel):
    """Root CKP document. Matches ckp_file JSON structure."""

    procedure_id: str
    version: str = "1.0.0"
    status: Literal["active", "draft", "approved", "inactive"] = "draft"
    effective_date: str = ""
    description: str = ""
    trigger: CKPTrigger = Field(default_factory=CKPTrigger)
    retrieval_metadata: CKPRetrievalMetadata = Field(default_factory=CKPRetrievalMetadata)
    global_config: CKPGlobalConfig = Field(default_factory=CKPGlobalConfig)
    variables_schema: CKPVariablesSchema = Field(default_factory=CKPVariablesSchema)
    workflow_graph: CKPWorkflowGraph
    provenance: CKPProvenance = Field(default_factory=CKPProvenance)


# ---------------------------------------------------------------------------
# Convenience: process-level view (name + environment + steps) for building
# ---------------------------------------------------------------------------


class CKPProcess(BaseModel):
    """Convenience model: process name, environment, and steps for one sequence. Used to build CKPDocument."""

    process_name: str
    environment_type: str
    steps: list[CKPStep] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
