from bill_agent.ui import MAX_UPLOADS, build_game_html, compact_total_text, elapsed_seconds, format_amount, spend_bar_label, spend_bar_percent


def test_elapsed_seconds_uses_one_non_negative_duration():
    assert elapsed_seconds(100.0, 104.25) == 4.25
    assert elapsed_seconds(104.25, 100.0) == 0.0


def test_waiting_game_is_self_contained_with_start_stop_and_no_external_urls():
    html = build_game_html()
    assert 'id="start"' in html
    assert 'id="stop"' in html
    assert 'id="restart"' in html
    assert 'id="mute"' in html
    assert 'id="see-results"' in html
    assert 'id="continue-playing"' in html
    assert 'id="hide-game"' in html
    assert "function checkReady" in html
    assert "results-ready-marker" in html
    assert "requestAnimationFrame" in html
    assert "Distance:" in html
    assert "function playRoar" in html
    assert "ROAR_MILESTONE=100" in html
    assert "localStorage" in html and "safeRead" in html and "safeWrite" in html
    assert "NEW RECORD!" in html and "First record set!" in html
    assert "http://" not in html
    assert "https://" not in html


def test_game_has_reset_controls_lion_and_spawn_gap_contract():
    html = build_game_html()
    assert 'id="restart"' in html
    assert "MIN_JUMP_GAP_MULTIPLIER = 1.2" in html
    assert "FIRST_OBSTACLE_DELAY = 1.5" in html
    assert "drawLion" in html
    assert "Game over - press Restart" in html
    assert "function startRun(resetState)" in html
    assert "restartButton.addEventListener('click', () => startRun(true))" in html
    assert "if (gameOver) startRun(true)" in html


def test_total_formatter_handles_int_float_and_string():
    assert format_amount(633) == "633.00"
    assert format_amount(850.0) == "850.00"
    assert format_amount("821.0") == "821.00"
    assert compact_total_text(633) == "Total: 633.00"
    assert compact_total_text(850.0) == "Total: 850.00"
    assert compact_total_text("821.0") == "Total: 821.00"


def test_upload_limit_is_20():
    assert MAX_UPLOADS == 20


def test_spend_bar_uses_total_share_and_minimum_width_contract():
    assert spend_bar_percent(234, 1000) == 23.4
    assert spend_bar_percent(1, 1000) < 1.5
    assert spend_bar_label(234, 1000) == "Rs 234.00 / 1,000.00"
    assert "%" not in spend_bar_label(234, 1000)
    source = __import__("pathlib").Path("app.py").read_text(encoding="utf-8")
    assert 'class="spend-fill"' in source
    assert 'class="spend-track"' in source
    assert "background:#2563eb" in source
    assert spend_bar_percent(234, 0) == 0.0
    assert spend_bar_label(0, 0) == "Rs 0.00 / 0.00"


def test_game_pacing_and_hud_contract():
    html = build_game_html()
    assert "DISTANCE_PER_SECOND=100/27" in html
    assert "firstObstaclePassed&&distance>=nextRoarDistance" in html
    assert 'class="game-hud"' in html
    assert 'id="best-bottom">Best:' in html
    bottom = html.split('<div class="game-bar">', 1)[1].split('</div><div id="message">', 1)[0]
    assert "Score:" not in bottom


def test_app_keeps_only_category_filter_and_four_sorts():
    source = __import__("pathlib").Path("app.py").read_text(encoding="utf-8")
    assert "Search vendor or filename" not in source
    assert 'st.slider("Amount range"' not in source
    assert 'st.date_input("Date range"' not in source
    assert 'Vendor: A to Z' not in source
    assert 'st.bar_chart' not in source
    assert '"Filter by category"' in source


def test_receipt_auditor_rename_contract():
    from pathlib import Path

    app_source = Path("app.py").read_text(encoding="utf-8")
    assert 'page_title="Receipt Auditor"' in app_source
    assert '<h1>Receipt Auditor</h1>' in app_source
    assert "Doesn\\'t just read receipts. Receipt Auditor audits them." in app_source
    assert "Bills ki photo daalo. Hisaab ready." not in app_source
    for filename in (
        "receipt_auditor_expenses.csv",
        "receipt_auditor_needs_review.csv",
        "receipt_auditor_expenses.xlsx",
        "receipt_auditor_review_report.xlsx",
    ):
        assert filename in app_source
    assert "Images are sent to Codex" in app_source
    assert "Receipt Auditor tests" in Path(".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert "receipt-auditor-agent" in Path("README.md").read_text(encoding="utf-8")
