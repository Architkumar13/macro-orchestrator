from langgraph.checkpoint.mongodb.aio import AsyncMongoDBSaver

from app.core.config import get_settings
from app.db.client import get_db

_saver: AsyncMongoDBSaver | None = None


async def get_checkpointer() -> AsyncMongoDBSaver:
    global _saver
    if _saver is None:
        s = get_settings()
        _saver = AsyncMongoDBSaver(
            client=get_db().client,
            db_name=s.mongodb_db,
            checkpoint_collection_name="lg_checkpoints",
            writes_collection_name="lg_writes",
        )
    return _saver
