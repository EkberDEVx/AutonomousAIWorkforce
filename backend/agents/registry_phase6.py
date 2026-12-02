from backend.agents.contracts_phase6 import AutonomousAgentDefinition


class AutonomousAgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, AutonomousAgentDefinition] = {}
        self._register_defaults()

    def register(self, agent: AutonomousAgentDefinition) -> None:
        if agent.id in self._agents:
            raise ValueError(f"Agent already registered: {agent.id}")
        self._agents[agent.id] = agent

    def get(self, agent_id: str) -> AutonomousAgentDefinition:
        if agent_id not in self._agents:
            raise KeyError(f"Unknown agent: {agent_id}")
        return self._agents[agent_id]

    def discover(self) -> list[AutonomousAgentDefinition]:
        return sorted(self._agents.values(), key=lambda agent: agent.id)

    def select_for_capabilities(self, required: tuple[str, ...]) -> AutonomousAgentDefinition | None:
        required_set = set(required)
        matches = [agent for agent in self._agents.values() if required_set.issubset(set(agent.capabilities))]
        return matches[0] if matches else None

    def select_by_task_type(self, task_type: str) -> AutonomousAgentDefinition | None:
        matches = [agent for agent in self._agents.values() if task_type in agent.supported_task_types]
        return matches[0] if matches else None

    def _register_defaults(self) -> None:
        common_output = {"type": "object", "required": ["status", "deliverables"]}
        definitions = [
            ("master", "Master Agent", "master", ("planning", "delegation", "verification"), ("planning",), ("analysis", "planning", "verification"), ("filesystem.read", "filesystem.write")),
            ("research", "Research Agent", "research", ("research", "source_analysis"), ("browser_navigate",), ("research",), ("browser.navigate", "filesystem.read")),
            ("software_architect", "Software Architect Agent", "architecture", ("architecture", "planning"), ("read_file", "write_file", "generate_markdown"), ("architecture", "design"), ("filesystem.read", "filesystem.write", "document.write")),
            ("coding", "Coding Agent", "coding", ("coding", "git", "terminal"), ("read_file", "write_file", "edit_file", "git_status", "git_diff", "git_commit", "python_execute"), ("implementation", "file_creation"), ("filesystem.read", "filesystem.write", "git.read", "git.write", "terminal.execute")),
            ("debugging", "Debugging Agent", "debugging", ("debugging", "terminal", "test_execution"), ("read_file", "edit_file", "python_execute", "git_diff"), ("debugging", "failure_recovery"), ("filesystem.read", "filesystem.write", "terminal.execute", "git.read")),
            ("testing", "Testing Agent", "testing", ("testing", "terminal", "test_execution"), ("read_file", "python_execute", "git_diff"), ("testing", "verification"), ("filesystem.read", "terminal.execute", "git.read")),
            ("data_analyst", "Data Analyst Agent", "data_analysis", ("data_analysis", "csv", "json"), ("generate_csv", "generate_json", "read_file", "python_execute"), ("analysis", "reporting"), ("filesystem.read", "filesystem.write", "document.write", "terminal.execute")),
            ("browser", "Browser Agent", "browser", ("browser", "research"), ("browser_navigate",), ("browser_research",), ("browser.navigate", "filesystem.read")),
            ("documentation", "Documentation Agent", "documentation", ("documentation", "markdown"), ("read_file", "write_file", "generate_markdown"), ("documentation", "reporting"), ("filesystem.read", "filesystem.write", "document.write")),
            ("quality_assurance", "Quality Assurance Agent", "quality_assurance", ("quality_assurance", "verification", "testing"), ("read_file", "file_metadata", "search_files", "python_execute"), ("qa_review", "verification"), ("filesystem.read", "terminal.execute")),
        ]
        for agent_id, name, role, capabilities, tools, task_types, permissions in definitions:
            self.register(AutonomousAgentDefinition(
                id=agent_id, name=name, description=f"Specialized {name.lower()} for the autonomous workforce",
                role=role, capabilities=capabilities, supported_tools=tools, supported_task_types=task_types,
                model_requirements={"structured_output": True, "tool_calling": True},
                system_instructions=f"Perform only assigned {role} work, use only permitted tools, and return typed results.",
                timeout_seconds=300, max_retries=2, required_permissions=permissions,
                input_schema={"type": "object"}, output_schema=common_output,
            ))
