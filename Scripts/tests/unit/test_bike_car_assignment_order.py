from assignment.assignment_period import AssignmentPeriod
import parameters.assignment as param
from types import SimpleNamespace


def test_bikes_use_current_car_flows_and_cars_remain_last():
    period = AssignmentPeriod.__new__(AssignmentPeriod)
    period.emme_matrices = {"bike": {"dist": "bike_distance"}}
    calls = []
    period._set_bike_volume_parameters = lambda: calls.append("bike_volume_parameters")
    period._set_car_and_transit_vdfs = lambda: calls.append("car_vdfs")
    period._calc_background_traffic = lambda include_trucks=False: calls.append(
        ("background", include_trucks))
    period._assign_cars = lambda criteria, lightweight=False: calls.append(
        ("cars", criteria, lightweight))
    period._set_bike_vdfs = lambda: calls.append("bike_vdfs")
    period._assign_bikes = lambda distance, links: calls.append(
        ("bikes", distance, links))

    period._assign_road_modes(
        param.stopping_criteria_fine, update_background=True)

    assert calls == [
        "bike_volume_parameters",
        "car_vdfs",
        ("background", False),
        ("cars", param.stopping_criteria_fine, False),
        "bike_vdfs",
        ("bikes", "bike_distance", "all"),
        "car_vdfs",
        ("cars", param.stopping_criteria_fine, False),
    ]


def test_bike_volume_parameters_reference_current_period():
    period = AssignmentPeriod.__new__(AssignmentPeriod)
    period.name = "iht"
    parameters = []
    period.emme_project = SimpleNamespace(
        create_extra_function_parameters=lambda **kwargs: parameters.append(kwargs))

    period._set_bike_volume_parameters()

    assert parameters == [{
        "el2": "@car_work_iht",
        "el3": "@car_leisure_iht",
        "el4": "@van_iht",
        "el5": "@truck_iht",
        "el6": "@trailer_truck_iht",
    }]
