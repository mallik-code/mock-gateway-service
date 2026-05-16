"""
Runtime-configurable settings for the mock gateway.
These can be changed at runtime via the /v1/admin/config endpoint without restarting the service.
"""


_config = {
    "timeout_sleep_seconds": 2,
    "timeout_fail_count": 0,
}

# Tracks how many timeout-triggering requests have been made since last reset.
_timeout_call_counter = 0


def get_config() -> dict:
    return {**_config, "_timeout_calls_so_far": _timeout_call_counter}


def update_config(updates: dict) -> dict:
    global _timeout_call_counter
    for key, value in updates.items():
        if key in _config:
            _config[key] = value
    # Reset counter whenever config is updated
    _timeout_call_counter = 0
    return get_config()


def should_timeout() -> bool:
    """
    Returns True if the current timeout-triggering request should actually fail.
    Returns False if it should succeed instead (fail_count exhausted).

    timeout_fail_count=0 means always fail (default, backward compatible).
    timeout_fail_count=1 means fail once, then succeed on retries.
    timeout_fail_count=N means fail N times, then succeed.
    """
    global _timeout_call_counter
    _timeout_call_counter += 1
    fail_count = _config["timeout_fail_count"]
    if fail_count == 0:
        return True  # Always fail
    return _timeout_call_counter <= fail_count
