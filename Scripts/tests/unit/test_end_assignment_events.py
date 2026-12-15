from types import SimpleNamespace

from events.event_handler import EventHandler
from events.results.accessibility_results import AccessibilityResults
from events.results.results_summary import ResultSummary
from utils.validation import Validation, bar_plot


def test_daily_results_accepts_legacy_validation_listener():
    calls = []

    class LegacyListener:
        def on_daily_results_aggregated(self, assignment_model, day_network):
            calls.append((assignment_model, day_network))

    handler = EventHandler(strict_mode=True)
    handler.register_listener(LegacyListener())
    # Compatibility should also work in strict mode, where tests can see errors.
    handler.on_daily_results_aggregated("assignment", "network", {})
    assert calls == [("assignment", "network")]


def test_end_assignment_skips_demand_only_results():
    printed = []
    resultdata = SimpleNamespace(print_line=lambda *args: printed.append(args))

    accessibility = AccessibilityResults()
    accessibility.ms = SimpleNamespace(resultdata=resultdata)
    accessibility.on_iteration_complete("last", {}, {})

    summary = ResultSummary()
    summary.ms = SimpleNamespace(resultdata=resultdata)
    assignment = SimpleNamespace(res_ass_classes=["car"])
    summary.on_daily_results_aggregated(
        assignment, None, {"kms": {"car": 42}})
    assert printed == [
        ("\nVehicle kilometres", "result_summary"),
        ("car:\t42", "result_summary"),
    ]


def test_empty_validation_group_can_render_html():
    validation = Validation()
    group = validation.create_group("Mode shares")
    group.add_visualization("Mode shares", bar_plot())
    assert "No validation data available." in validation.to_html()
