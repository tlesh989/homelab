#!/usr/bin/python
# -*- coding: utf-8 -*-

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r"""
module: truenas_api
short_description: Make a single authenticated call to the TrueNAS websocket API
description:
  - In check mode only read-only methods are called; any other method returns an empty result.
options:
  host:
    description: TrueNAS hostname or IP address.
    required: true
    type: str
  api_key:
    description: TrueNAS API key (from TRUENAS_API_KEY env var via Doppler).
    required: true
    type: str
    no_log: true
  method:
    description: Websocket API method (e.g. iscsi.portal.query).
    required: true
    type: str
  params:
    description: Positional parameters passed to the method call.
    type: list
    default: []
  validate_certs:
    description: Verify TLS certificate. Set false for self-signed certs.
    type: bool
    default: true
  job:
    description: Wait for a job method (e.g. app.create) to finish and fail if the job fails.
    type: bool
    default: false
"""

import time

from ansible.module_utils.basic import AnsibleModule


def is_read_only(method):
    """Allowlist: anything not named here is never sent in check mode."""
    return method.endswith((".query", ".config")) or method == "filesystem.stat"


def main():
    """
    Perform a single authenticated call to a TrueNAS websocket API method and exit the Ansible module with the result.

    This function parses module parameters (host, api_key, method, params, validate_certs), opens a websocket Client to wss://{host}/api/current, authenticates using the provided API key, invokes the requested method with the given positional parameters, and exits via module.exit_json(changed=False, result=result). The module will fail with a clear message if the required truenas_api_client package is not installed, if authentication fails, or if the API call raises an exception.
    """
    module = AnsibleModule(
        argument_spec=dict(
            host=dict(type="str", required=True),
            api_key=dict(type="str", required=True, no_log=True),
            method=dict(type="str", required=True),
            params=dict(type="list", default=[]),
            validate_certs=dict(type="bool", default=True),
            job=dict(type="bool", default=False),
        ),
        supports_check_mode=True,
    )

    host = module.params["host"]
    api_key = module.params["api_key"]
    method = module.params["method"]
    if module.check_mode and not is_read_only(method):
        module.exit_json(changed=False, result={})

    params = module.params["params"]
    validate_certs = module.params["validate_certs"]

    try:
        from truenas_api_client import Client
    except ImportError:
        module.fail_json(
            msg=(
                "truenas_api_client is required. "
                "Install: pip install 'truenas-api-client @ "
                "git+https://github.com/truenas/api_client.git@TS-25.10.3'"
            )
        )

    uri = f"wss://{host}/api/current"

    # Each task opens a new session and logs in, so a long role run trips TrueNAS's
    # per-client rate limit ([EBUSY] Rate Limit Exceeded). The limit rejects a call
    # before it runs, so waiting and retrying is safe even for create methods.
    # ponytail: fixed 30 s waits, 3 retries; reuse one session per play if runs grow.
    for attempt in range(4):
        try:
            with Client(uri=uri, verify_ssl=validate_certs) as c:
                if not c.call('auth.login_with_api_key', api_key):
                    module.fail_json(msg="TrueNAS authentication failed: invalid API key")
                # Job methods (e.g. app.create) return a job id at once; job=True
                # waits for the job and raises if it fails.
                result = c.call(method, *params, job=module.params["job"])
            break
        except Exception as e:
            if "Rate Limit Exceeded" in str(e) and attempt < 3:
                time.sleep(30)
                continue
            module.fail_json(msg=f"TrueNAS API call '{method}' failed: {e}")

    module.exit_json(changed=False, result=result)


if __name__ == "__main__":
    main()
