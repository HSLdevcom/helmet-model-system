# Share of demand that will be simulated in agent model
from typing import Any, Dict, List, Tuple, Union
import pandas as pd
import numpy as np

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from datahandling.zonedata import ZoneData

agent_demand_fraction = 1.0

# Seed number for population attributes:
# int = fixed seed and same population for each run
# None = different population for each run
population_draw = 31

# Seeds for agent choices when FIXED_AGENT_SEEDS is enabled. The Python stream
# also covers car use, tour generation, and secondary destination choices.
mode_choice_draw = 32
destination_choice_draw = 33
income_draw = 34

# Age groups in zone data
age_groups: List[Tuple[int, int]] = [ #changed to list for type checker
        (7, 17),
        (18, 29),
        (30, 49),
        (50, 64),
        (65, 99),
]

### DEMAND MODEL REFERENCES ###

tour_purposes: List[Dict[str, Any]] = [ #changed to list for type checker
    {
        "name": "hw",
        "orig": "home",
        "dest": "work",
        "area": "metropolitan",
    },
    {
        "name": "hc",
        "orig": "home",
        "dest": "comprehensive_school",
        "area": "metropolitan",
    },
    {
        "name": "hu",
        "orig": "home",
        "dest": "tertiary_education",
        "area": "metropolitan",
    },
    {
        "name": "hs",
        "orig": "home",
        "dest": "shopping",
        "area": "metropolitan",
    },
    {
        "name": "ho",
        "orig": "home",
        "dest": "other",
        "area": "metropolitan",
    },
    {
        "name": "hh",
        "orig": "home",
        "dest": "home",
        "area": "metropolitan",
    },
    {
        "name": "wo",
        "orig": "source",
        "dest": "other",
        "source": ("hw",),
        "area": "all",
    },
    {
        "name": "oo",
        "orig": "source",
        "dest": "other",
        "source": ("hc", "hu", "hs", "ho",),
        "area": "all",
    },
    {
        "name": "hoo",
        "orig": "home",
        "dest": "any",
        "sec_dest": "any",
        "source": ("hw", "hc", "hu", "hs", "ho", "wo", "oo",),
        "area": "metropolitan",
    },
    {  # Only for calculation of work-force accessibility, not assigned
        "name": "wh",
        "orig": "work",
        "dest": "source",
        "area": "metropolitan",
    },
    {
        "name": "hwp",
        "orig": "home",
        "dest": "work",
        "area": "peripheral",
    },
    {
        "name": "hop",
        "orig": "home",
        "dest": "other",
        "area": "peripheral",
    },
    {
        "name": "sop",
        "orig": "home",
        "dest": "source",
        "area": "peripheral",
    },
    {
        "name": "oop",
        "orig": "source",
        "dest": "other",
        "source": ("sop",),
        "area": "all",
    },
]
# Tour purpose zone intervals
# Some demand models have separate sub-region parameters,
# hence need sub-intervals defined.
purpose_areas: Dict[str, Union[Tuple[int,int],Tuple[int,int,int]]] = {
    "metropolitan": (0, 6000, 16000),
    "peripheral": (16000, 32000),
    "all": (0, 6000, 32000),
    "external": (34031, 34999),
}
areas = {
    "helsinki_cbd": (0, 999),
    "helsinki_other": (1000, 1999),
    "lauttasaari": (1000, 1014),
    "espoo_vant_kau": (2000, 5999),
    "surrounding": (6000, 15999),
    "surround_train": (
        (6000, 6999),
        (10000, 11999),
        (13000, 14999),
        (15500, 15999),
    ),
    "surround_other": (
        (7000, 9999),
        (12000, 12999),
        (15000, 15499),
    ),
    "peripheral": (16000, 31999),
    "external": (34031, 34999),
}
municipalities = {
    "Helsinki": (0, 1999),
    "Espoo": (2000, 3499),
    "Kauniainen": (3500, 3999),
    "Vantaa": (4000, 5999),
    "Kirkkonummi": (6000, 6999),
    "Vihti": (7000, 7999),
    "Nurmijarvi": (8000, 8999),
    "Tuusula": (9000, 9999),
    "Kerava": (10000, 10999),
    "Jarvenpaa": (11000, 11999),
    "Sipoo": (12000, 12999),
    "Mantsala": (13000, 13999),
    "Hyvinkaa": (14000, 14999),
    "Pornainen": (15000, 15499),
    "Siuntio": (15500, 15999),
    "Raasepori": (17000, 17499),
    "Hanko": (17500, 17999),
    "Inkoo": (18000, 18499),
    "Karkkila": (18500, 18999),
    "Lohja": (19000, 19999),
    "Porvoo": (20000, 20999),
    "Pukkila": (21000, 21499),
    "Askola": (21500, 21999),
    "Myrskyla": (22000, 22499),
    "Lapinjarvi": (22500, 22999),
    "Loviisa": (23000, 23999),
    "Salo": (24000, 24499),
    "Somero": (24500, 24999),
    "Hameenlinna": (25000, 25999),
    "Janakkala": (26000, 26499),
    "Hattula": (26500, 26999),
    "Loppi": (27000, 27499),
    "Tammela": (27500, 27999),
    "Riihimaki": (28000, 28999),
    "Hausjarvi": (29000, 29499),
    "Karkola": (29500, 29999),
    "Orimattila": (30000, 30499),
    "Hollola": (30500, 30999),
    "Lahti": (31000, 31999),
}
kela_codes = {
    18: "Askola",
    49: "Espoo",
    61: "Forssa",
    78: "Hanko",
    82: "Hattula",
    86: "Hausjarvi",
    88: "Heinola",
    91: "Helsinki",
    92: "Vantaa",
    98: "Hollola",
    106: "Hyvinkaa",
    109: "Hameenlinna",
    142: "Iitti",
    149: "Inkoo",
    165: "Janakkala",
    169: "Jokioinen",
    186: "Jarvenpaa",
    224: "Karkkila",
    235: "Kauniainen",
    245: "Kerava",
    257: "Kirkkonummi",
    286: "Kouvola",
    316: "Karkola",
    398: "Lahti",
    407: "Lapinjarvi",
    444: "Lohja",
    433: "Loppi",
    434: "Loviisa",
    504: "Myrskyla",
    505: "Mantsala",
    543: "Nurmijarvi",
    560: "Orimattila",
    611: "Pornainen",
    638: "Porvoo",
    616: "Pukkila",
    624: "Pyhtaa",
    635: "Palkane",
    710: "Raasepori",
    694: "Riihimaki",
    734: "Salo",
    753: "Sipoo",
    755: "Siuntio",
    761: "Somero",
    834: "Tammela",
    858: "Tuusula",
    908: "Valkeakoski",
    927: "Vihti",
}
area_aggregation = (
    "helsinki_cbd",
    "helsinki_other",
    "espoo_vant_kau",
    "surround_train",
    "surround_other",
    "peripheral",
)
helsinki_cbd = (
    (25500485.22, 6670292.79),
    (25500113.55, 6673489.08),
    (25500206.01, 6674219.76),
    (25499290.41, 6674802.09),
    (25499887.56, 6676162.52),
    (25499179.77, 6677001.66),
    (25499324.67, 6677489.18),
    (25499116.86, 6677867.67),
    (25499197.08, 6678075.14),
    (25498885.23, 6678310.97),
    (25498883.07, 6678695.60),
    (25498027.56, 6679029.91),
    (25497200.97, 6678835.01),
    (25496572.08, 6678417.84),
    (25495643.82, 6678288.74),
    (25495718.82, 6678613.43),
    (25495215.72, 6678541.07),
    (25494930.06, 6677273.16),
    (25494137.91, 6677151.48),
    (25493932.98, 6676022.04),
    (25493452.62, 6675415.07),
    (25492719.18, 6673875.36),
    (25494293.55, 6672560.53),
    (25494289.62, 6669969.36),
    (25496587.35, 6669967.52),
    (25496587.89, 6670410.54),
    (25497356.88, 6670409.62),
    (25499970.42, 6667780.03),
    (25499637.69, 6668606.90),
    (25499538.96, 6669673.01),
    (25500485.22, 6670292.79),
)
savu_intervals = (-88.77957,-86.55685,-84.52870,-80.08194,-75.85278,-70.95986,9999)
tour_length_intervals = (0, 1, 3, 5, 10, 20, 30, 40, float("inf"))
noise_population_levels = (
    "50_54", "55_59", "60_64", "65_69", "70_74", "75_plus")

# Set to True only when running a scenario to calibrate these factors.
calibrate_noise_population_factors = False

pop_share_per_noise_area = {
    "helsinki_cbd": {
        "50_54": 0.02882,
        "55_59": 0.05004,
        "60_64": 0.06506,
        "65_69": 0.07216,
        "70_74": 0.02020,
        "75_plus": 0.00001,
    },
    "helsinki_other": {
        "50_54": 0.00554,
        "55_59": 0.00982,
        "60_64": 0.01679,
        "65_69": 0.02141,
        "70_74": 0.00209,
        "75_plus": 0.00001,
    },
    "espoo_vant_kau": {
        "50_54": 0.00215,
        "55_59": 0.00318,
        "60_64": 0.00370,
        "65_69": 0.00189,
        "70_74": 0.00015,
        "75_plus": 0.00001,
    },
    "surround_train": {
        "50_54": 0.00200,
        "55_59": 0.00444,
        "60_64": 0.00457,
        "65_69": 0.00486,
        "70_74": 0.00017,
        "75_plus": 0.00001,
    },
    "surround_other": {
        "50_54": 0.00141,
        "55_59": 0.00359,
        "60_64": 0.00372,
        "65_69": 0.00396,
        "70_74": 0.00013,
        "75_plus": 0.00001,
    },
    "peripheral": {
        "50_54": 0.00000,
        "55_59": 0.00000,
        "60_64": 0.00000,
        "65_69": 0.00000,
        "70_74": 0.00000,
        "75_plus": 0.00000,
    },
}

# 2022 target population counts by noise level.
noise_population_targets = {
    "helsinki": {
        "55_59": 118076,
        "60_64": 90426,
        "65_69": 45922,
        "70_74": 2117,
        "75_plus": 0,
    },
    "espoo_vantaa_kauniainen": {
        "55_59": 93199,
        "60_64": 49665,
        "65_69": 10447,
        "70_74": 392,
        "75_plus": 26,
    },
    "muu_paakaupunkiseutu": {
        "55_59": 211275,
        "60_64": 140091,
        "65_69": 56369,
        "70_74": 2509,
        "75_plus": 26,
    },
}

noise_population_helsinki_cbd_share = 0.35

noise_population_55_plus_targets = {
    "surround_train": 50000,
    "surround_other": 25000,
}

noise_population_factor_groups = {
    "helsinki_cbd": "helsinki",
    "helsinki_other": "helsinki",
    "espoo_vant_kau": "espoo_vantaa_kauniainen",
    "surround_train": "muu_paakaupunkiseutu",
    "surround_other": "muu_paakaupunkiseutu",
    "peripheral": "muu_paakaupunkiseutu",
}

noise_population_calibration_areas = {
    "helsinki": ("helsinki_cbd", "helsinki_other"),
    "espoo_vantaa_kauniainen": ("espoo_vant_kau",),
    "muu_paakaupunkiseutu": (
        "helsinki_cbd", "helsinki_other", "espoo_vant_kau"),
}

# Noise attenuation settings used by EmmeAssignmentModel.calc_noise.
noise_reference_distance = 10.0
noise_near_db_per_doubling = 8.2
noise_far_db_per_doubling = 4.0
noise_transition_doublings = 1.4

# Enable to calibrate attenuation using assigned traffic at the last iteration.
noise_calibration_enabled = False
noise_calibration_areas = (
    "helsinki_cbd",
    "helsinki_other",
    "espoo_vant_kau",
)
# Shares for 55-59, 60-64, 65-69, 70-74, and 75+ dB, respectively.
noise_calibration_targets = (0.51, 0.34, 0.14, 0.0099, 0.0001)
# Adaptive weights use the symmetric target/prediction ratio, capped to avoid
# a zero predicted share overwhelming the other bands.
noise_calibration_max_relative_weight = 10.0
noise_calibration_bounds = {
    "near_db_per_doubling": (0.5, 10.0),
    "far_db_per_doubling": (2.0, 10.0),
    "transition_doublings": (0.1, 7.0),
}
noise_calibration_grid_points = 5
noise_calibration_passes = 4

# Parking time function
def parking_time(zone_data: 'ZoneData') -> pd.Series:
    density: pd.Series = (zone_data['population'] + zone_data['workplaces']) / zone_data['zone_area']
    return 0.05993817*np.sqrt(density) + 5.24176150
