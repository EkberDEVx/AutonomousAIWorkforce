from backend.agents.contracts import AgentExecutionRequest, AgentExecutionResult


async def execute_deterministic(request: AgentExecutionRequest) -> AgentExecutionResult:
    return AgentExecutionResult(
        agent_id=request.agent_id,
        status="completed",
        output={"objective": request.objective, "verified": True, "mode": "deterministic"},
    )
