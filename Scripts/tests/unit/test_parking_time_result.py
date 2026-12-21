import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from events.results.parking_time_result import ParkingTimeResult


class Matrix:
    def __init__(self, name):
        self.name = name
        self.values = None
        self.scenario_id = None

    def set_numpy_data(self, values, scenario_id=None):
        self.values = values
        self.scenario_id = scenario_id


class EmmeBank:
    dimensions = {'destination_matrices': 40}

    def __init__(self):
        self.matrices = {}

    def matrix(self, matrix_id):
        return self.matrices.get(matrix_id)


class EmmeProject:
    def __init__(self):
        self.modeller = SimpleNamespace(emmebank=EmmeBank())

    def create_matrix(self, matrix_id, matrix_name, matrix_description):
        self.modeller.emmebank.matrices[matrix_id] = Matrix(matrix_name)


class ParkingTimeResultTest(unittest.TestCase):
    def test_unsaved_matrices_use_md1_and_reuse_it(self):
        project = EmmeProject()
        assignment = SimpleNamespace(
            emme_project=project, mod_scenario=SimpleNamespace(id='7'),
            save_matrices=False)
        zones = SimpleNamespace(
            zone_numbers=np.array([101, 102]),
            all_zone_numbers=np.array([101, 102, 901]))
        with tempfile.TemporaryDirectory() as directory:
            result_dir = Path(directory) / 'run'
            result_dir.mkdir()
            listener = ParkingTimeResult()
            listener.on_model_system_initialized(
                None, '', '', '', directory, assignment, 'run')
            listener.on_parking_time_calculated(zones, np.array([4.0, 9.0]))

            matrix = project.modeller.emmebank.matrix('md1')
            np.testing.assert_array_equal(matrix.values, [4.0, 9.0, 0.0])
            self.assertEqual(matrix.scenario_id, '7')
            self.assertEqual(matrix.name, 'parking_time')
            self.assertEqual(pd.read_csv(result_dir / 'parking_time.csv').parking_time.tolist(), [4.0, 9.0])

            listener.on_parking_time_calculated(zones, np.array([5.0, 10.0]))
            self.assertIs(project.modeller.emmebank.matrix('md1'), matrix)
            np.testing.assert_array_equal(matrix.values, [5.0, 10.0, 0.0])

    def test_saved_matrices_use_each_period_block(self):
        project = EmmeProject()
        assignment = SimpleNamespace(
            emme_project=project, mod_scenario=SimpleNamespace(id='7'),
            save_matrices=True, first_matrix_id=100,
            time_periods=['aht', 'pt', 'iht'])
        zones = SimpleNamespace(
            zone_numbers=np.array([101, 102]),
            all_zone_numbers=np.array([101, 102, 901]))
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'run').mkdir()
            listener = ParkingTimeResult()
            listener.on_model_system_initialized(
                None, '', '', '', directory, assignment, 'run')
            listener.on_parking_time_calculated(zones, np.array([4.0, 9.0]))

        bank = project.modeller.emmebank
        self.assertEqual(set(bank.matrices), {'md11', 'md21', 'md31'})
        for matrix_id, period in [('md11', 'aht'), ('md21', 'pt'), ('md31', 'iht')]:
            matrix = bank.matrix(matrix_id)
            self.assertEqual(matrix.name, f'parking_time_{period}')
            np.testing.assert_array_equal(matrix.values, [4.0, 9.0, 0.0])
            self.assertEqual(matrix.scenario_id, '7')

    def test_mock_assignment_keeps_csv_output(self):
        zones = SimpleNamespace(zone_numbers=np.array([101]))
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'run').mkdir()
            listener = ParkingTimeResult()
            listener.on_model_system_initialized(
                None, '', '', '', directory, object(), 'run')
            listener.on_parking_time_calculated(zones, np.array([3.0]))
            self.assertTrue((Path(directory) / 'run' / 'parking_time.csv').exists())
