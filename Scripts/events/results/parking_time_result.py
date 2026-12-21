from pathlib import Path
from typing import TYPE_CHECKING
import pandas as pd
import numpy as np


from events.model_system_event_listener import ModelSystemEventListener

if TYPE_CHECKING:
    from modelsystem import ModelSystem
    from assignment.emme_assignment import AssignmentModel
    from datahandling.zonedata import ZoneData


class ParkingTimeResult(ModelSystemEventListener):
    """
    A class to print calculated parking time to results directory.
    """
    result_path: Path
    """ The path to the result file. """
    assignment_model: 'AssignmentModel'
    
    def __init__(self):
        super().__init__()
    
    def on_model_system_initialized(self,
                                    model_system: 'ModelSystem',
                                    zone_data_path: str, 
                                    base_zone_data_path: str, 
                                    base_matrices_path: str,
                                    results_path: str, 
                                    assignment_model: 'AssignmentModel', 
                                    name: str) -> None:
        # Get result path when model system is initialized
        self.result_path = Path(results_path) / name / 'parking_time.csv'
        self.assignment_model = assignment_model

    def on_parking_time_calculated(self, zone_data: 'ZoneData', parking_time: np.ndarray):
        # Create a DataFrame from parking_time using purpose.zone_data zone numbers as index
        df = pd.DataFrame(parking_time, index=zone_data.zone_numbers, columns=['parking_time'])
        df.index.name = 'zone_id'
        # Save the DataFrame to a CSV file
        df.to_csv(self.result_path)
        self._write_emme_matrix(zone_data, parking_time)

    def _write_emme_matrix(self, zone_data: 'ZoneData', parking_time: np.ndarray) -> None:
        # The mock assignment has no Emme bank.
        emme_project = getattr(self.assignment_model, 'emme_project', None)
        if emme_project is None:
            return

        emmebank = emme_project.modeller.emmebank
        # Forecast parking times cover the internal and peripheral zones. Emme's
        # destination vector also contains external zones, which have zero time.
        values = np.zeros(len(zone_data.all_zone_numbers), dtype=float)
        values[:len(parking_time)] = parking_time

        if self.assignment_model.save_matrices:
            matrix_numbers = [
                (self.assignment_model.first_matrix_id // 100 + period) * 10 + 1
                for period in range(len(self.assignment_model.time_periods))]
            names = [f'parking_time_{period}'
                     for period in self.assignment_model.time_periods]
        else:
            matrix_numbers = [1]
            names = ['parking_time']

        capacity = emmebank.dimensions['destination_matrices']
        if max(matrix_numbers) > capacity:
            raise ValueError(
                f'Emme needs at least {max(matrix_numbers)} destination matrices; '
                'increase the database dimensions')
        for number, name in zip(matrix_numbers, names):
            matrix = emmebank.matrix(f'md{number}')
            if matrix is not None and matrix.name != name:
                raise ValueError(
                    f'md{number} is already used by {matrix.name!r}; '
                    'parking time cannot overwrite it')

        for number, name in zip(matrix_numbers, names):
            matrix_id = f'md{number}'
            matrix = emmebank.matrix(matrix_id)
            if matrix is None:
                emme_project.create_matrix(
                    matrix_id=matrix_id, matrix_name=name,
                    matrix_description='Parking time (minutes)')
                matrix = emmebank.matrix(matrix_id)
            matrix.set_numpy_data(
                values, scenario_id=self.assignment_model.mod_scenario.id)
