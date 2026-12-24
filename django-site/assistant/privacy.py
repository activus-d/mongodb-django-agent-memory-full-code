import functools
import os

from bson import ObjectId
from pymongo import MongoClient

from .models import Conversation


@functools.cache
def _client():
    # One client, and so one connection pool, for every privacy request.
    return MongoClient(
        os.environ["MONGODB_URI"], appname="devrel-tutorial-python-django-memory-repo"
    )


def remembered_about(visitor_id):
    """Return the sentences Agent Engine has saved about one visitor."""
    project_id = os.environ["AE_PROJECT_ID"]
    client = _client()
    database = client[f"mdb_memory_{project_id}"]
    return [
        document["content"]
        for name in ("memory_semantic", "memory_episodic")
        for document in database[name].find(
            {"user_id": visitor_id}, {"content": 1}
        )
        if document.get("content")
    ]


def erase_visitor(visitor_id):
    """Remove matching records and chats for one visitor."""
    if not visitor_id:
        return
    project_id = os.environ["AE_PROJECT_ID"]
    by_visitor = [{"user_id": visitor_id}, {"payload.user_id": visitor_id}]

    client = _client()
    # Agent Engine keeps memory and run records in these two databases.
    collections = [
        database[name]
        for database in (
            client[f"mdb_memory_{project_id}"],
            client[f"mdb_store_{project_id}"],
        )
        for name in database.list_collection_names()
    ]
    # Some records carry only a session ID, so find the visitor's sessions first.
    session_ids = {
        document["session_id"]
        for collection in collections
        for document in collection.find({"$or": by_visitor}, {"session_id": 1})
        if document.get("session_id")
    }
    query = {
        "$or": by_visitor
        + [
            {"session_id": {"$in": list(session_ids)}},
            {"payload.session_id": {"$in": list(session_ids)}},
        ]
    }
    for collection in collections:
        collection.delete_many(query)

    # Django's own copy of those chats. Messages are deleted with them.
    chat_ids = [
        ObjectId(session_id.removeprefix("django-"))
        for session_id in session_ids
        if session_id.startswith("django-")
    ]
    Conversation.objects.filter(pk__in=chat_ids).delete()
