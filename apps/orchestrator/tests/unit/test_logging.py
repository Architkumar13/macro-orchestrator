import json

from app.core.logging import configure_logging, get_logger


def test_get_logger_emits_json(capsys):
    configure_logging(level="INFO")
    log = get_logger("test")
    log.info("hello", run_id="r1", user_id="u1")
    captured = capsys.readouterr()
    payload = json.loads(captured.out.strip().split("\n")[-1])
    assert payload["event"] == "hello"
    assert payload["run_id"] == "r1"
    assert payload["user_id"] == "u1"
    assert payload["level"] == "info"
