from backend.agents.contracts import AgentDefinition


AGENTS: dict[str, AgentDefinition] = {
    "master": AgentDefinition(id="master", name="Master Agent", role="coordinator", description="Owns objectives and final delivery", capabilities=("planning", "delegation", "verification")),
    "research": AgentDefinition(id="research", name="Research Agent", role="research", description="Compares sources and produces reports", capabilities=("research", "source_analysis", "document_generation")),
    "coding": AgentDefinition(id="coding", name="Coding Agent", role="software_development", description="Implements and refactors authorized code", capabilities=("code", "git", "terminal")),
    "testing": AgentDefinition(id="testing", name="Testing Agent", role="quality", description="Creates and runs deterministic tests", capabilities=("test_generation", "test_execution", "regression_analysis")),
}
