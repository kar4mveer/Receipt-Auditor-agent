from bill_agent.ui import build_game_html, elapsed_seconds


def test_elapsed_seconds_uses_one_non_negative_duration():
    assert elapsed_seconds(100.0, 104.25) == 4.25
    assert elapsed_seconds(104.25, 100.0) == 0.0


def test_waiting_game_is_self_contained_with_start_stop_and_no_external_urls():
    html = build_game_html()
    assert 'id="start"' in html
    assert 'id="stop"' in html
    assert "requestAnimationFrame" in html
    assert "http://" not in html
    assert "https://" not in html
