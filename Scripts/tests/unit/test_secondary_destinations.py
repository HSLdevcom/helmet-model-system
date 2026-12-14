from types import SimpleNamespace
from unittest.mock import patch

import numpy
import pytest

from datatypes.purpose import SecDestPurpose
from modelsystem import ModelSystem


def make_purpose(generation):
    purpose = SecDestPurpose.__new__(SecDestPurpose)
    purpose.name = "hoo"
    purpose.bounds = slice(0, generation.shape[1])
    purpose.sources = [SimpleNamespace(bounds=slice(0, generation.shape[0]))]
    purpose.tours = {"car": generation.copy()}
    purpose.attracted_tours = {"car": numpy.zeros(generation.shape[1])}

    def calc_prob(mode, impedance, orig, dests):
        count = (numpy.count_nonzero(dests)
                 if isinstance(dests, numpy.ndarray) else len(dests))
        weights = numpy.arange(1, generation.shape[1] + 1, dtype=float)
        return numpy.tile((weights / weights.sum())[:, None], (1, count))

    purpose.calc_prob = calc_prob
    return purpose


@pytest.mark.parametrize("generation, expected_generation", [
    ([0.04, 0.03, 0.02], [0.0, 0.0, 0.0]),  # Legacy all-below-cutoff behavior.
    ([0.1, 0.1, 0.0], [0.0, 0.0, 0.0]),     # Exactly at the cutoff.
    ([0.2, 0.03, 0.4], [0.21, 0.0, 0.42]),  # Redistribute small flows.
    ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0]),
])
def test_distribution_preserves_legacy_threshold_behavior(generation, expected_generation):
    source = numpy.array([generation])
    purpose = make_purpose(source)
    impedance = {"time": numpy.zeros((3, 3))}

    first = purpose.distribute_tours("car", impedance, 0)
    second = purpose.distribute_tours("car", impedance, 0)

    expected = numpy.outer(expected_generation, numpy.array([1, 2, 3]) / 6)
    numpy.testing.assert_allclose(first.tour_matrix, expected)
    numpy.testing.assert_allclose(second.tour_matrix, expected)
    numpy.testing.assert_allclose(purpose.tours["car"], [expected_generation])
    numpy.testing.assert_allclose(
        purpose.attracted_tours["car"], 2 * first.tour_matrix.sum(axis=0))


def test_distribution_can_accumulate_worker_local_attractions():
    purpose = make_purpose(numpy.array([[0.2, 0.3, 0.4]]))
    totals = numpy.zeros(3)
    demand = purpose.distribute_tours(
        "car", {"time": numpy.zeros((3, 3))}, 0, attraction_totals=totals)

    numpy.testing.assert_allclose(totals, demand.tour_matrix.sum(axis=0))
    numpy.testing.assert_array_equal(purpose.attracted_tours["car"], 0)


def run_distribution(workers, fail=False):
    purpose = make_purpose(numpy.array([
        [0.04, 0.03, 0.02],
        [0.2, 0.03, 0.4],
        [0.3, 0.5, 0.1],
    ]))
    if fail:
        def calc_prob(*args):
            raise ValueError("Invalid secondary probabilities")
        purpose.calc_prob = calc_prob
    model = ModelSystem.__new__(ModelSystem)
    model.ass_model = SimpleNamespace(nr_zones=3, time_periods=["aht", "pt", "iht"])
    from assignment.departure_time import DepartureTimeModel
    model.dtm = DepartureTimeModel(3)
    with patch.dict("parameters.assignment.performance_settings",
                    {"number_of_processors": workers}):
        model._distribute_sec_dests(
            purpose, "car", {"car": {"time": numpy.zeros((3, 3))}})
    return model, purpose


def test_parallel_distribution_matches_serial_and_repeats():
    serial, serial_purpose = run_distribution(1)
    parallel, parallel_purpose = run_distribution(2)
    repeated, repeated_purpose = run_distribution(2)

    numpy.testing.assert_allclose(
        parallel_purpose.attracted_tours["car"],
        serial_purpose.attracted_tours["car"])
    assert parallel_purpose.attracted_tours["car"].sum() == pytest.approx(1.53)
    numpy.testing.assert_array_equal(
        repeated_purpose.attracted_tours["car"],
        parallel_purpose.attracted_tours["car"])
    for period in serial.dtm.demand:
        for ass_class in serial.dtm.demand[period]:
            numpy.testing.assert_allclose(
                parallel.dtm.demand[period][ass_class],
                serial.dtm.demand[period][ass_class], rtol=1e-6)
            numpy.testing.assert_array_equal(
                repeated.dtm.demand[period][ass_class],
                parallel.dtm.demand[period][ass_class])


def test_worker_errors_propagate():
    with pytest.raises(ValueError, match="Invalid secondary probabilities"):
        run_distribution(2, fail=True)
