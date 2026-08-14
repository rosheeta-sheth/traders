from backend.tracers import LogTracer, make_trace_id


def test_make_trace_id_format():
    trace_id = make_trace_id("warren")
    assert trace_id.startswith("trace_")
    # total length after 'trace_' must be 32 chars, per the docstring contract
    assert len(trace_id) - len("trace_") == 32


def test_make_trace_id_contains_tag():
    trace_id = make_trace_id("cathie")
    assert "cathie" in trace_id


def test_make_trace_id_unique_across_calls():
    ids = {make_trace_id("ray") for _ in range(20)}
    assert len(ids) == 20


class _FakeTraceOrSpan:
    def __init__(self, trace_id):
        self.trace_id = trace_id


def test_get_name_extracts_tag():
    tracer = LogTracer()
    trace_id = make_trace_id("george")
    name = tracer.get_name(_FakeTraceOrSpan(trace_id))
    assert name == "george"


def test_get_name_none_when_no_zero_separator():
    tracer = LogTracer()
    # A trace_id with no '0' after the prefix (unlikely in practice, but the
    # method should degrade gracefully rather than raising).
    name = tracer.get_name(_FakeTraceOrSpan("trace_abcdefghijklmnopqrstuvwxyzabcd"))
    assert name is None
