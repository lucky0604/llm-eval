import sys
import types


def monkeypatch_langfuse_success(monkeypatch):
    class DummyLangfuse:
        def __init__(self, public_key, secret_key, host):
            self.public_key = public_key
            self.secret_key = secret_key
            self.host = host
        def trace(self, **kwargs):
            class TraceObj:
                id = "trace-id"
                def flush(self):
                    pass
            return TraceObj()
    lang_mod = types.SimpleNamespace(Langfuse=DummyLangfuse)
    sys.modules['langfuse'] = lang_mod
    return DummyLangfuse


def test_init_langfuse_success(monkeypatch):
    DummyLangfuse = monkeypatch_langfuse_success(monkeypatch)
    from app.eval.runner import _init_langfuse
    lf = _init_langfuse({"public_key": "pk", "host": "https://example.com", "secret_key": "sec"})
    assert lf is not None
    assert isinstance(lf, DummyLangfuse)


def test_init_langfuse_failure(monkeypatch):
    class FailLangfuse:
        def __init__(self, public_key, secret_key, host):
            raise RuntimeError("init fail")
    sys.modules['langfuse'] = types.SimpleNamespace(Langfuse=FailLangfuse)
    from app.eval.runner import _init_langfuse
    lf = _init_langfuse({"public_key": "pk", "host": "https://example.com"})
    assert lf is None


def test_validate_langfuse_config_success(monkeypatch):
    # Patch Langfuse with a simple health() method
    class DummyLangfuse:
        def __init__(self, public_key, secret_key, host):
            pass
        def health(self):
            return True
    import app.api.admin as admin
    sys.modules['langfuse'] = types.SimpleNamespace(Langfuse=DummyLangfuse)
    res = admin._validate_langfuse_config(public_key="pk", host=None, secret_key=None)
    assert res.valid is True
    assert res.error is None


def test_validate_langfuse_config_invalid_host(monkeypatch):
    import app.api.admin as admin
    res = admin._validate_langfuse_config(public_key="pk", host="ftp://badhost", secret_key=None)
    assert res.valid is False
    assert res.error is not None


def test_validate_langfuse_config_missing_public_key(monkeypatch):
    import app.api.admin as admin
    res = admin._validate_langfuse_config(public_key=None, host=None, secret_key=None)
    assert res.valid is False
    assert res.error is not None


def test_settings_out_includes_validation_status():
    import app.api.admin as admin
    from app.models.settings import PlatformSettings

    settings = PlatformSettings(
        langfuse_public_key="pk",
        langfuse_secret_key="encrypted-secret",
        langfuse_host="https://example.com",
        max_dataset_file_size_mb=100,
        max_concurrent_evaluations=2,
    )

    result = admin._settings_out(settings, langfuse_validation_status="OK: Langfuse configuration validated")

    assert result.langfuse_public_key == "pk"
    assert result.langfuse_secret_key_configured is True
    assert result.langfuse_validation_status == "OK: Langfuse configuration validated"
