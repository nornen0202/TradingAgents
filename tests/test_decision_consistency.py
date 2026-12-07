import json

import pytest

from tradingagents.eval.decision_consistency import decision_consistency, main


TICKERS = tuple(f"T{i}" for i in range(10))


def _run(*, rating="BUY", action="STARTER", reverse=False):
    return {"tickers": [
        {"ticker": ticker, "status": "success", "decision": {
            "rating": rating, "entry_action": action, "conviction_score": i if reverse else 100 - i,
        }}
        for i, ticker in enumerate(TICKERS)
    ]}


def _metric(matched, compared, possible, rate):
    return {"matched": matched, "compared": compared, "possible": possible, "rate": rate}


def test_three_identical_runs_agree_on_all_metrics():
    reordered = _run()
    reordered["tickers"].reverse()
    for row in reordered["tickers"]:
        row["decision"] = json.dumps(row["decision"])

    result = decision_consistency([_run(), reordered, _run()])

    assert result == {"runs": 3, "tickers": 10, "rating": _metric(30, 30, 30, 1),
                      "entry_action": _metric(30, 30, 30, 1), "top5": _metric(15, 15, 15, 1)}


def test_disjoint_top_fives_and_different_judgments():
    result = decision_consistency([_run(), _run(rating="SELL", action="EXIT", reverse=True)])

    assert result["rating"] == result["entry_action"] == _metric(0, 10, 10, 0)
    assert result["top5"] == _metric(0, 5, 5, 0)


def test_partial_top_five_overlap_and_ties_use_ticker_order():
    tied = _run()
    for row in tied["tickers"]:
        row["decision"]["conviction_score"] = 50
    tied["tickers"].reverse()
    shifted = _run()
    shifted["tickers"][5]["decision"]["conviction_score"] = 100

    assert decision_consistency([tied, shifted])["top5"] == _metric(4, 5, 5, 0.8)


def test_missing_rows_and_duplicate_tickers_reduce_comparison_coverage():
    partial = _run()
    rows = partial["tickers"]
    rows[0]["decision"].pop("rating")
    rows[1]["decision"]["entry_action"] = None
    rows[2]["decision"]["conviction_score"] = True
    rows.append({**rows[3], "ticker": " t3 "})
    rows[4]["status"] = "failed"
    rows.pop(5)

    result = decision_consistency([_run(), partial, _run()])

    assert result["rating"] == result["entry_action"] == _metric(22, 22, 30, 1)
    assert result["top5"] == _metric(5, 5, 15, 1)


@pytest.mark.parametrize("runs", [[], [_run()], [{}, {"tickers": []}], [_run(), {}]])
def test_empty_or_unpaired_runs_have_no_agreement_estimate(runs):
    result = decision_consistency(runs)

    for field in ("rating", "entry_action", "top5"):
        assert result[field]["compared"] == 0
        assert result[field]["rate"] is None


def test_cli_reads_saved_files_and_rejects_a_repeated_path(tmp_path, capsys):
    left, right = tmp_path / "left.json", tmp_path / "right.json"
    left.write_text(json.dumps(_run()), encoding="utf-8")
    right.write_text(json.dumps(_run()), encoding="utf-8-sig")

    assert main([str(left), str(right)]) == 0
    assert json.loads(capsys.readouterr().out)["top5"]["rate"] == 1

    with pytest.raises(SystemExit) as exc:
        main([str(left), str(left)])
    assert exc.value.code == 2
    assert "duplicate run file" in capsys.readouterr().err
