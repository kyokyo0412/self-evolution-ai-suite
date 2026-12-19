"""Check engineering decisions and evidence reuse from a staged installation."""
import unittest
from unittest.mock import patch

from test_tdd_agent_quality import StagedTools


class Decisions(StagedTools):
    def test_architecture(self):
        tool = "architecture.py"
        local = dict(constraints={"durable": False}, scores={"cost": 5, "latency": 5},
                     evidence="Restart lost the queue", risk="Volatile state",
                     mitigation="Replay from durable input")
        durable = dict(constraints={"durable": True}, scores={"cost": 2, "latency": 3},
                       evidence="Restart retained job 42", risk="Schema migration",
                       mitigation="Read both versions during rollout")
        data = dict(required=["durable"], priorities=["latency", "cost"],
                    options={"memory": local, "database": durable},
                    selected="database", reason="Only durable store survives restart",
                    reconsider="Upstream guarantees durable replay")

        def verify(status="BLOCKED"):
            return self.invoke(tool, [self.write("architecture.json", data)], status)

        self.assertEqual(verify("PASS")["eligible"], ["database"])
        for key, value in (("selected", "memory"), ("options", {"memory": local}),
                           ("required", []), ("priorities", ["cost", "cost"]),
                           ("reconsider", "TODO")):
            with patch.dict(data, {key: value}):
                verify()
        for key, value in (("constraints", {"durable": 1}), ("scores", {"cost": 3}),
                           ("scores", {"cost": 1, "latency": True}), ("mitigation", "")):
            with patch.dict(durable, {key: value}):
                verify()
        with patch.dict(durable["constraints"], durable=False):
            verify()
        local["constraints"]["durable"] = True
        verify()
        local["scores"]["latency"] = 1
        verify("PASS")
        local["scores"] = durable["scores"]
        self.assertEqual(len(verify("PASS")["leaders"]), 2)
        self.coverage(tool)


if __name__ == "__main__":
    unittest.main()
