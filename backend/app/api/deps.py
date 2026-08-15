from typing import Annotated

from fastapi import Depends

from app.services.session_service import SessionStore, get_session_store

SessionStoreDep = Annotated[SessionStore, Depends(get_session_store)]
