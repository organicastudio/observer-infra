from unittest.mock import AsyncMock

import pytest

from app.transaction import attributable_mutation


@pytest.mark.asyncio
async def test_attributable_mutation_commits_without_rollback():
    session = AsyncMock()

    async with attributable_mutation(session):
        pass

    session.flush.assert_awaited_once()
    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_attributable_mutation_rolls_back_when_commit_fails():
    session = AsyncMock()
    session.commit.side_effect = RuntimeError("commit failed")

    with pytest.raises(RuntimeError, match="commit failed"):
        async with attributable_mutation(session):
            pass

    session.flush.assert_awaited_once()
    session.commit.assert_awaited_once()
    session.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_attributable_mutation_rolls_back_when_body_fails():
    session = AsyncMock()

    with pytest.raises(ValueError, match="receipt failed"):
        async with attributable_mutation(session):
            raise ValueError("receipt failed")

    session.commit.assert_not_awaited()
    session.rollback.assert_awaited_once()
