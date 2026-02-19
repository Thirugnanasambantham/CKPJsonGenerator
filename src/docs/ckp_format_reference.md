# CKP file format reference

This project targets the **CKP (orchestrator) file format** described and sampled here:

- **Syntax reference:** [ckp_file_syntex.txt](https://github.com/karuppusamym/ckp_file/blob/main/ckp_file_syntex.txt)
- **Sample workflow:** [sample_workflow_multi_agent.json](https://github.com/karuppusamym/ckp_file/blob/main/sample_workflow_multi_agent.json)
- **Repo:** [github.com/karuppusamym/ckp_file](https://github.com/karuppusamym/ckp_file)

## Root structure

- `procedure_id`, `version`, `status`, `effective_date`, `description`
- `trigger` — manual | scheduled | webhook | event | file_watch
- `retrieval_metadata` — intents, business_domain, applicability, keywords
- `global_config` — timeouts, retries, checkpointing, audit, etc.
- `variables_schema` — required / optional variables
- `workflow_graph` — `start_node` + `nodes` (node_id → node definition)
- `provenance` — compiled_on, compiler_agent_version, sources

## Workflow graph

- **workflow_graph.start_node:** node_id string
- **workflow_graph.nodes:** object mapping node_id → node definition

## Node definition

- **agent:** MasterAgent | WEB | DESKTOP | LLMAgent | EMAIL | API | DATABASE
- **type:** sequence | logic | loop | parallel | processing | verification | llm_action | terminate | subflow | human_approval | transform | …
- **description**, **next_node**, **is_checkpoint**, **sla**, **telemetry**
- For **type: sequence:** `steps` (array of step), `validations`, `error_handlers`

## Step (inside sequence)

- **step_id** (string), **action** (string), **target** (string, optional), **value** (any, optional)
- Optional: wait_ms, wait_after_ms, timeout_ms, output_variable, url, method, body, file_path, keys, etc.
- **action_catalog:** generic, desktop, web, email, api, database, file (see syntax file).

Our Pydantic models in `app/models.py` are aligned with this schema for serialization and validation.
