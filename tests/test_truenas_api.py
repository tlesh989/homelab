"""Check mode must never send a TrueNAS call that can change the NAS."""

import importlib.util
import pathlib
import sys
import types

import pytest

MODULE = pathlib.Path(__file__).parent.parent / "roles/truenas/library/truenas_api.py"


class Exit(Exception):
    pass


def run(monkeypatch, method, check_mode):
    """Run the module with fake Ansible and TrueNAS clients; return the methods it called."""
    calls = []

    class FakeModule:
        def __init__(self, **kwargs):
            self.check_mode = check_mode
            self.params = dict(host="h", api_key="k", method=method, params=[], validate_certs=False, job=False)

        def exit_json(self, **kwargs):
            raise Exit

        def fail_json(self, **kwargs):
            raise AssertionError(kwargs)

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def call(self, name, *args, **kwargs):
            calls.append(name)
            return True

    basic = types.ModuleType("ansible.module_utils.basic")
    basic.AnsibleModule = FakeModule
    client = types.ModuleType("truenas_api_client")
    client.Client = FakeClient
    monkeypatch.setitem(sys.modules, "ansible", types.ModuleType("ansible"))
    monkeypatch.setitem(sys.modules, "ansible.module_utils", types.ModuleType("ansible.module_utils"))
    monkeypatch.setitem(sys.modules, "ansible.module_utils.basic", basic)
    monkeypatch.setitem(sys.modules, "truenas_api_client", client)

    spec = importlib.util.spec_from_file_location("truenas_api", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(Exit):
        module.main()
    return calls


@pytest.mark.parametrize("method", ["app.create", "ups.update", "service.start", "filesystem.setperm", "a.query.b"])
def test_check_mode_never_sends_writes(monkeypatch, method):
    assert run(monkeypatch, method, check_mode=True) == []
    assert run(monkeypatch, method, check_mode=False) == ["auth.login_with_api_key", method]


@pytest.mark.parametrize("method", ["app.query", "ups.config", "filesystem.stat"])
def test_check_mode_sends_reads(monkeypatch, method):
    assert run(monkeypatch, method, check_mode=True) == ["auth.login_with_api_key", method]
