from dataclasses import dataclass


@dataclass(frozen=True)
class TimeoutConfig:

    gemini_generation: int = 30

    gemini_embedding: int = 30

    mcp_call: int = 20

    database_call: int = 10


TIMEOUTS = TimeoutConfig()