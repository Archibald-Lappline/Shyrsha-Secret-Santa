import io
import logging

from app.infrastructure.log_redaction import MASK, RedactSecretsFilter, install_log_redaction, redact

TOKEN = "1234567890:AAH" + "x" * 32
URL = f"https://api.telegram.org/bot{TOKEN}/getUpdates"


def capture(name: str = "t.redaction") -> tuple[logging.Logger, io.StringIO, logging.Handler]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(RedactSecretsFilter())
    logger = logging.getLogger(name)
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger, stream, handler


def test_redact_masks_tokens_only():
    assert redact(URL) == f"https://api.telegram.org/bot{MASK}/getUpdates"
    assert redact("group 1234567890 has 3 members") == "group 1234567890 has 3 members"


def test_token_is_masked_in_messages_args_and_tracebacks():
    logger, stream, handler = capture()
    try:
        logger.info(f"HTTP Request: POST {URL}")
        logger.info("HTTP Request: POST %s %s", URL, '"HTTP/1.1 200 OK"')
        try:
            raise RuntimeError(f"failed {URL}")
        except RuntimeError:
            logger.exception("call failed")
    finally:
        logger.removeHandler(handler)
    out = stream.getvalue()
    assert TOKEN not in out
    assert out.count(MASK) == 3
    assert '"HTTP/1.1 200 OK"' in out


def test_httpx_request_lines_are_silenced():
    install_log_redaction()
    assert not logging.getLogger("httpx").isEnabledFor(logging.INFO)
    assert logging.getLogger("httpx").isEnabledFor(logging.WARNING)
