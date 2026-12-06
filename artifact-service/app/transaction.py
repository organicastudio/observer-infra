from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def attributable_mutation(session: AsyncSession) -> AsyncIterator[None]:
    """
    Fail-closed mutation boundary.

    The canonical row mutation, revision receipt and event must all be staged
    in the same PostgreSQL transaction. If any step or the commit fails, the
    transaction is rolled back and no canonical mutation is confirmed.
    """
    try:
        yield
        await session.flush()
        await session.commit()
    except BaseException:
        await session.rollback()
        raise
