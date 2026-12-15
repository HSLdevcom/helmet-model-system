import random
from types import SimpleNamespace
import unittest

import numpy

from datatypes.tour import Tour
from events.results.agent_model_results import AgentModelResults
from modelsystem import AgentModelSystem


class AgentSeedTest(unittest.TestCase):
    def test_fixed_seeds_repeat_agent_and_tour_draws(self):
        python_state = random.getstate()
        numpy_state = numpy.random.get_state()
        try:
            model = AgentModelSystem.__new__(AgentModelSystem)
            model.fixed_agent_seeds = True
            purpose = SimpleNamespace(
                name="hw",
                modes=["car", "transit"],
                sec_dest_purpose=SimpleNamespace(
                    gen_model=SimpleNamespace(param={"hw": 0.1})),
            )
            origin = SimpleNamespace(index=0)

            def draw_sequence():
                model._seed_agent_choices()
                car_use_draw = random.random()
                tour = Tour(purpose, origin, person_id=1)
                return (
                    car_use_draw, tour._is_car_passenger,
                    tour._mode_draw.copy(), tour._dest_draw,
                    tour._sec_dest_gen_draw, tour._sec_dest_draw,
                )

            first = draw_sequence()
            second = draw_sequence()
            self.assertEqual(first[:2], second[:2])
            numpy.testing.assert_array_equal(first[2], second[2])
            self.assertEqual(first[3:], second[3:])
        finally:
            random.setstate(python_state)
            numpy.random.set_state(numpy_state)

    def test_fixed_seeds_repeat_exported_income_draws(self):
        python_state = random.getstate()
        try:
            class PersonStub:
                tours = []

                def calc_income(self):
                    self.income = random.gauss(0, 1)

                def __str__(self):
                    return str(self.income)

            lines = []
            resultdata = SimpleNamespace(
                print_line=lambda line, filename: lines.append((filename, line)))
            dm = SimpleNamespace(
                predict_income=lambda: None, population=[PersonStub()])
            listener = AgentModelResults()
            listener.ms = SimpleNamespace(
                fixed_agent_seeds=True, dm=dm, resultdata=resultdata)

            listener.on_agent_model_results_calculated({})
            first_income = dm.population[0].income
            listener.on_agent_model_results_calculated({})
            self.assertEqual(first_income, dm.population[0].income)
        finally:
            random.setstate(python_state)
