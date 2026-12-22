"""P1, P2, P4, P5 on the 10-command set (runs eval_poc.main and checks its exit code)."""

import eval_poc


def test_success_criteria_v2():
    assert eval_poc.main([]) == 0
