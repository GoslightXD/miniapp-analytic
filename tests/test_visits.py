import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fastapi import HTTPException

from app.routers.visits import register_visit


def result(value):
    query_result = Mock()
    query_result.scalar_one_or_none.return_value = value
    return query_result


class RegisterVisitTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = AsyncMock()
        self.db.add = Mock()
        self.db.get.return_value = object()
        self.user = SimpleNamespace(id=42)

    async def test_records_identified_visit_and_utc_day(self):
        self.db.execute.side_effect = [result(42), result(None)]
        response = await register_visit(7, "search", self.db, self.user)

        self.assertEqual(response, {"ok": True, "skipped": False})
        visit = self.db.add.call_args.args[0]
        self.assertEqual((visit.app_id, visit.user_id, visit.source), (7, 42, "search"))
        self.assertEqual(visit.day, visit.ts.date())
        self.assertEqual(visit.ts.utcoffset().total_seconds(), 0)
        self.db.commit.assert_awaited_once()

    async def test_repeat_for_same_user_and_app_is_skipped(self):
        self.db.execute.side_effect = [result(42), result(12)]
        response = await register_visit(7, "catalog", self.db, self.user)

        self.assertEqual(response, {"ok": True, "skipped": True})
        self.db.add.assert_not_called()
        self.db.commit.assert_not_awaited()
        self.db.rollback.assert_awaited_once()

        statement = self.db.execute.await_args_list[1].args[0]
        params = statement.compile().params.values()
        self.assertIn(42, params)
        self.assertIn(7, params)

    async def test_unknown_app_returns_404(self):
        self.db.get.return_value = None
        with self.assertRaises(HTTPException) as error:
            await register_visit(7, "direct", self.db, self.user)
        self.assertEqual(error.exception.status_code, 404)
        self.db.add.assert_not_called()


if __name__ == "__main__":
    unittest.main()
