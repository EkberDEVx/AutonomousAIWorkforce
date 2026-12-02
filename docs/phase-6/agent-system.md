# Agent System

The autonomous registry declares ten dynamic agent definitions: Master, Research, Software Architect, Coding, Debugging, Testing, Data Analyst, Browser, Documentation, and Quality Assurance.

Selection is capability/task-type driven. Models and tools are declared per agent; no provider SDK or tool invocation is directly embedded in registry records. Unavailable capabilities and incompatible model requirements are returned as explicit limitations.

Agent communication is persisted using typed `AgentMessage` records with conversation, task, correlation, sender, recipient, message type, payload, and timestamp fields.
