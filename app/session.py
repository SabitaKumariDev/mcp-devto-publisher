import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class Session:
    id: str
    protocol_version: str
    client_info: dict
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def create(self, protocol_version: str, client_info: dict, session_id: str | None = None) -> Session:
        if session_id is None:
            session_id = str(uuid.uuid4())
        session = Session(
            id=session_id,
            protocol_version=protocol_version,
            client_info=client_info,
        )
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def delete(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None
