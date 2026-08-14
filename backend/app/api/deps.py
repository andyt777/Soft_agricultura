"""Dependinte comune pentru rute (stil FastAPI modern, cu Annotated)."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Etapa 3 va adauga aici: CurrentUserDep, CurrentDeviceDep
