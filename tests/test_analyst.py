"""The AI analyst's query guard, and its conversation with a stand-in for Claude. No key needed."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import anthropic
import httpx2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analyst"))
import ask
import guard

GOOD = [
    "SELECT version, round(intended_effect * 100, 2) AS points FROM mart_patch_verdict ORDER BY 2",
    (
        "SELECT i.character, i.effect, p.effect AS drift_before FROM marts.mart_patch_impact i "
        "JOIN marts.mart_patch_placebo p USING (version, character_id) WHERE i.version = '1.04' "
        "AND (i.effect_low > 0 OR i.effect_high < 0) ORDER BY abs(i.effect) DESC LIMIT 5"
    ),
    (
        "WITH d AS (SELECT date_day, sum(wins)::numeric / nullif(sum(games), 0) AS r "
        "FROM fct_character_daily GROUP BY date_day) SELECT date_day, r - lag(r) OVER (ORDER BY "
        "date_day) FROM d"
    ),
    (
        "SELECT date_trunc('month', date_day) AS month, count(*) FILTER (WHERE reviews > 9), "
        "percentile_cont(0.5) WITHIN GROUP (ORDER BY share_positive) FROM fct_reviews_daily GROUP BY 1"
    ),
    (
        "SELECT game FROM dim_game WHERE EXISTS (SELECT 1 FROM fct_reviews_daily r "
        "WHERE r.app_id = dim_game.app_id) UNION ALL SELECT 'x; DROP TABLE y'"
    ),
    "SELECT string_agg(character, ', ') FROM mart_patch_impact WHERE change_type IN ('buff')",
]
BAD = [
    "",
    "not sql at all (",
    "INSERT INTO marts.dim_game VALUES (1)",
    "WITH x AS (DELETE FROM dim_game RETURNING *) SELECT * FROM x",
    "SELECT * INTO copied FROM dim_game",
    "SELECT * FROM dim_game FOR UPDATE",
    "SELECT 1; SELECT 2",
    "SET statement_timeout = 0",
    "COPY dim_game TO '/tmp/x'",
    "EXPLAIN ANALYZE SELECT 1",
    "DO $$ BEGIN END $$",
    "SELECT * FROM staging.patch",
    'SELECT * FROM "raw"."steam_review"',
    "SELECT * FROM other.marts.dim_game",
    "SELECT * FROM pg_user",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM dim_game WHERE app_id IN (SELECT app_id FROM raw.steam_review)",
    "SELECT * FROM mart_dota_patch_verdict",
    # The name exists only inside the inner query, so the outer one would reach the system view.
    "SELECT * FROM (WITH pg_user AS (SELECT 1) SELECT * FROM pg_user) a, pg_user",
    "WITH RECURSIVE r AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM r) SELECT * FROM r",
    "SELECT * FROM generate_series(1, 1000000000)",
    "SELECT generate_series(1, 1000000000)",
    "SELECT * FROM unnest(ARRAY[1, 2])",
    "SELECT pg_sleep(100)",
    "SELECT pg_catalog.pg_sleep(100)",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT lo_create(0)",
    "SELECT pg_read_file('postgresql.conf')",
    "SELECT current_user",
    "SELECT version()",
    "SELECT repeat('x', 1000000000)",
    "SELECT query_to_xml('SELECT * FROM pg_user', true, true, '')",
    "SELECT $1",
    "SELECT '" + "x" * 6000 + "'",
]


class GuardTest(unittest.TestCase):
    def test_useful_queries_pass(self):
        for sql in GOOD:
            with self.subTest(sql):
                self.assertTrue(guard.check(sql))

    def test_everything_else_is_blocked(self):
        for sql in BAD:
            with self.subTest(sql[:80]), self.assertRaises(guard.Blocked):
                guard.check(sql)

    def test_comments_are_dropped(self):
        self.assertNotIn("hidden", guard.check("SELECT 1 /* hidden */ -- hidden"))


class AnalystTest(unittest.TestCase):
    """Runs the real Claude library against a local stand-in, which records each request."""

    def analyst(self, *replies: str | dict, model: str = ask.MODEL, stop: str = "end_turn"):
        self.requests = []
        waiting = list(replies)

        def reply(request):
            self.requests.append(json.loads(request.content))
            text = waiting.pop(0)
            body = {
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": model,
                "stop_reason": stop,
                "stop_sequence": None,
                "usage": {"input_tokens": 1000, "output_tokens": 100},
                "content": [
                    {"type": "text", "text": text if isinstance(text, str) else json.dumps(text)}
                ],
            }
            return httpx2.Response(200, json=body)

        client = anthropic.Anthropic(
            api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(reply))
        )
        with mock.patch.object(ask, "tables", return_value="dim_game (app_id, game)"):
            return ask.Analyst(client, model)

    def test_answers_with_its_query_and_rows(self):
        analyst = self.analyst({"sql": "SELECT game FROM dim_game", "refusal": ""}, "Tekken 8.")
        with mock.patch.object(ask, "run", return_value=(["game"], [("Tekken 8",)], False)):
            reply = analyst.ask("Which game?")
        self.assertEqual(reply["answer"], "Tekken 8.")
        self.assertEqual(reply["sql"], "SELECT game FROM dim_game")
        self.assertIn("Tekken 8", self.requests[1]["messages"][0]["content"])
        self.assertEqual(self.requests[0]["fallbacks"], "default")
        self.assertAlmostEqual(analyst.cost, 2 * (1000 * 4 + 100 * 20) / 1e6)

    def test_refusal_runs_nothing(self):
        analyst = self.analyst({"sql": "", "refusal": "No weather here."})
        with mock.patch.object(ask, "run") as run:
            self.assertEqual(analyst.ask("Will it rain?"), {"refusal": "No weather here."})
        run.assert_not_called()

    def test_a_blocked_query_gets_one_second_try(self):
        bad = {"sql": "SELECT * FROM raw.steam_review", "refusal": ""}
        analyst = self.analyst(bad, bad)
        with mock.patch.object(guard, "connect") as connect, self.assertRaises(guard.Blocked):
            analyst.ask("Show me every review")
        connect.assert_not_called()
        self.assertEqual(len(self.requests), 2)
        self.assertIn("raw.steam_review is not allowed", str(self.requests[1]["messages"]))

    def test_an_unfinished_reply_runs_nothing(self):
        analyst = self.analyst({"sql": "SELECT 1", "refusal": ""}, stop="refusal")
        with mock.patch.object(ask, "run") as run, self.assertRaises(ask.NoAnswer):
            analyst.ask("Anything")
        run.assert_not_called()

    def test_haiku_is_sent_no_fallback(self):
        analyst = self.analyst({"sql": "", "refusal": "No."}, model="claude-haiku-5-5")
        analyst.ask("Anything")
        self.assertNotIn("fallbacks", self.requests[0])


if __name__ == "__main__":
    unittest.main()
