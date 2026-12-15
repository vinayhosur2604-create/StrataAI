from ui.components import status_badge, agent_card, timeline, tool_log, error_banner


def test_known_statuses_get_matching_class():
    for s in ["active", "success", "waiting", "processing", "failed", "idle"]:
        assert f"s-{s}" in status_badge(s)


def test_unknown_status_falls_back_to_idle():
    assert "s-idle" in status_badge("banana")
    assert "s-idle" in status_badge(None)


def test_dynamic_text_is_escaped():
    html = agent_card("<script>x</script>", "role", "idle", "<b>hi</b>")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<b>" not in html


def test_empty_states_render():
    assert "No steps yet" in timeline([])
    assert "No tool calls yet" in tool_log([])


def test_failed_tool_entry_marked():
    assert "err" in tool_log([{"time": "t", "tool": "x", "message": "m", "ok": False}])


def test_error_banner_escapes():
    assert "&lt;" in error_banner("<oops>")


def test_hero_uses_status_colors_and_defaults_idle():
    from ui.hero import agent_network
    html = agent_network({"planner": "failed", "executor": "processing"})
    assert "#FF4D4D" in html and "#FFC700" in html
    assert "#00C853" in agent_network()  # all idle
