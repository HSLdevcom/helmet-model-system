from argparse import ArgumentParser, ArgumentTypeError
from pathlib import Path
import sys
import os
from glob import glob

import utils.config
import utils.log as log
from utils.archive import archive_run
from assignment.emme_assignment import EmmeAssignmentModel
from assignment.mock_assignment import MockAssignmentModel
from events.event_handler import EventHandler
from modelsystem import ModelSystem, AgentModelSystem
import parameters.assignment as assignment_params
from datahandling.matrixdata import MatrixData
from utils.validation import Validation
from utils.fast_converge import FastConvergence


def main(args):
    if args.number_of_processors is not None:
        assignment_params.performance_settings['number_of_processors'] = args.number_of_processors

    # Used to format major iteration log messages
    def log_header(msg, log_width=72):
        return msg.center(log_width, "-")

    # Set up filepaths
    base_zonedata_path: str = os.path.join(args.baseline_data_path, "2023_zonedata")
    base_matrices_path: str = os.path.join(args.baseline_data_path, "base_matrices")
    forecast_zonedata_path: str = args.forecast_data_path
    results_path: str = args.results_path
    emme_project_path: str = args.emme_path
    
    # The following checks will be moved to helmet_validate_inputfiles.py at a later date
    if args.save_matrices:
        final_matrix_id = int(args.first_matrix_id)+299
        log.debug(f"Separate Emme scenarios activated, matrices will be saved with IDs from {args.first_matrix_id} to {final_matrix_id}.")
        import inro.emme.desktop.app as _app # type: ignore
        app = _app.start_dedicated(project=emme_project_path, visible=False, user_initials="HSL")
        dim = app.data_explorer().active_database().core_emmebank.dimensions
        full_matrix_space = dim['full_matrices']
        if final_matrix_id >= full_matrix_space:
            msg = f"Not enough space for matrices. Final matrix ID would be {final_matrix_id}, but only {full_matrix_space} are available. \
                Increase the 'full matrices' space in EMME Modeller > Data management > Database > Change database dimensions."
            log.error(msg)
            raise ValueError(msg)
    if args.use_fixed_transit_cost:
        # Raise error if there is no cost matrix in results folder
        cost_matrix_path = os.path.join(results_path, args.scenario_name, "Matrices", "cost_aht.omx")
        if not os.path.exists(cost_matrix_path):
            msg = "Precalculated transit cost matrix not found. " \
            + "Please uncheck the 'Käytä esilaskettua joukkoliikenteen kustannusmatriisia' " \
            + "option in Helmet UI's scenario settings to calculate transit cost."
            log.error(msg)
            raise FileNotFoundError(msg)
    if args.end_assignment_only:
        # Raise error if there is no demand matrix in results folder
        matrix_path = os.path.join(results_path, args.scenario_name, "Matrices")
        demand_matrix_path = os.path.join(results_path, args.scenario_name, "Matrices", "demand_aht.omx")
        if not os.path.exists(demand_matrix_path):
            msg = "Matrices not found for this scenario. Please uncheck the " \
            + "'Aja vain loppusijoittelu' option in Helmet UI's scenario settings, " \
            + f"or copy the demand matrices from base scenario to [{matrix_path}]."
            log.error(msg)
            raise FileNotFoundError(msg)
        # Else set iterations to 0, so that only the last iteration is run
        iterations = 0
    elif args.iterations > 0:
        iterations = args.iterations
    else:
        raise ArgumentTypeError(
            "Iteration number {} not valid".format(args.iterations))
    log_extra = {
        "status": {
            "name": args.scenario_name,
            "state": "starting",
            "current": 0,
            "completed": 0,
            "failed": 0,
            "total": iterations,
            "log": log.filename,
            "converged": 0,
        }
    }
    # Check input data folders/files exist
    if not os.path.exists(base_zonedata_path):
        raise NameError(
            "Baseline zonedata directory '{}' does not exist.".format(
                base_zonedata_path))
    if not os.path.exists(base_matrices_path):
        raise NameError(
            "Baseline zonedata directory '{}' does not exist.".format(
                base_matrices_path))
    if not os.path.exists(forecast_zonedata_path):
        raise NameError(
            "Forecast data directory '{}' does not exist.".format(
                forecast_zonedata_path))

    if getattr(args, "archive_run", True):
        archive_path = archive_run(args, Path(__file__).resolve().parent.parent)
        log.info(f"Archived model system and forecast inputs to {archive_path}")
    
    estimation_data_path = None
    if args.export_estimation_data:
        estimation_data_path = Path(results_path) / args.scenario_name / 'estimation'
        estimation_data_path.mkdir(parents=True, exist_ok=True)
    
    # Initialize event handler and load event listeners
    event_handler = EventHandler(args.strict_mode)
    # Load event listeners from 'events/results' folder
    event_handler.load_listeners(Path(__file__).parent / 'events' / 'results')

    # Setup validation if validation folder exists
    validation = Validation()
    validation_path = Path(forecast_zonedata_path) / 'validations'
    if validation_path.exists():
        # Load event listeners from 'forecast/validation' folder
        event_handler.load_listeners(validation_path)
        event_handler.on_validation_initialized(validation, validation_path)
    
    # Notify event listeners that simulation is starting    
    event_handler.on_simulation_started(Path(forecast_zonedata_path),
                                        Path(results_path) / args.scenario_name,
                                        args)
    
    # Choose and initialize the Traffic Assignment (supply)model
    if args.do_not_use_emme:
        log.info("Initializing MockAssignmentModel...")
        mock_result_path = os.path.join(
            results_path, args.scenario_name, "Matrices")
        if not os.path.exists(mock_result_path):
            raise NameError(
                "Mock Results directory {} does not exist.".format(
                    mock_result_path))
        ass_model = MockAssignmentModel(MatrixData(mock_result_path))
    else:
        if not os.path.isfile(emme_project_path):
            raise NameError(
                ".emp project file not found in given '{}' location.".format(
                    emme_project_path))
        log.info("Initializing Emme...")
        from assignment.emme_bindings.emme_project import EmmeProject
        ass_model = EmmeAssignmentModel(
            EmmeProject(emme_project_path),
            first_scenario_id=args.first_scenario_id,
            event_handler=event_handler,
            separate_emme_scenarios=args.separate_emme_scenarios,
            save_matrices=args.save_matrices,
            first_matrix_id=args.first_matrix_id)
    # Initialize model system (wrapping Assignment-model,
    # and providing demand calculations as Python modules)
    # Read input matrices (.omx) and zonedata (.csv)
    log.info("Initializing matrices and models...", extra=log_extra)
    if args.is_agent_model:
        model = AgentModelSystem(
            forecast_zonedata_path, base_zonedata_path, base_matrices_path,
            results_path, ass_model, args.scenario_name, event_handler, 
            estimation_data_path, fixed_agent_seeds=args.fixed_agent_seeds)
    else:
        model = ModelSystem(
            forecast_zonedata_path, base_zonedata_path, base_matrices_path,
            results_path, ass_model, args.scenario_name, event_handler,
            estimation_data_path)
    log_extra["status"]["results"] = model.mode_share
    model.cdm.set_car_growth(constant=args.car_growth_constant,
                             factor=args.car_growth_factor)

    # Run traffic assignment simulation for N iterations,
    # on last iteration model-system will save the results
    log_extra["status"]["state"] = "preparing"
    log.info(
        "Starting simulation with {} iterations...".format(iterations),
        extra=log_extra)
    log.info(log_header(" Starting base demand assignment "), extra=log_extra)
    impedance = model.assign_base_demand(
        args.use_fixed_transit_cost, iterations==0, fixed_network=args.fixed_network)
    log.info(log_header(" Base demand assignment completed "))
    log_extra["status"]["state"] = "running"
    fast_convergence = FastConvergence(args.fast_converge and iterations > 0)
    if fast_convergence.active:
        log.info("FAST_CONVERGE: 50/50 car impedance feedback until both demand-gap thresholds pass")
    i = 1
    while i <= iterations:
        log_extra["status"]["current"] = i
        previous_impedance = impedance
        try:
            if i == iterations:
                log.info(log_header(f" Starting final iteration "), extra=log_extra)
                impedance = model.run_iteration(impedance, "last",args.export_estimation_data)
            else:
                log.info(log_header(f" Starting iteration {i} "), extra=log_extra)
                impedance = model.run_iteration(impedance, i,args.export_estimation_data)
            log_extra["status"]["completed"] += 1
        except Exception as error:
            log_extra["status"]["failed"] += 1
            log.error("Exception at iteration {}".format(i), error)
            log.error(
                "Fatal error occured, simulation aborted.", extra=log_extra)
            break
        gap = model.convergence[-1] # Last iteration convergence
        convergence_criteria_fulfilled = gap["max_gap"] < args.max_gap and gap["rel_gap"] < args.rel_gap
        was_relaxed = fast_convergence.active
        impedance, convergence_eligible = fast_convergence.update(
            previous_impedance, impedance, convergence_criteria_fulfilled,
            is_final=i == iterations)
        if was_relaxed and not fast_convergence.active:
            if i == iterations:
                log.info("FAST_CONVERGE: thresholds first met in final iteration; no unrelaxed verification was possible")
            else:
                log.info("FAST_CONVERGE: thresholds met; released 50/50 feedback. Checking convergence with raw impedance next.")
        if i == iterations:
            log_extra["status"]['state'] = 'finished'
        elif convergence_eligible:
            iterations = i + 1  # Set iterations to current iteration + 1, so that the last iteration is run
        #This is here separately because the model can converge in the last iteration as well
        if convergence_eligible:
            log_extra["status"]["converged"] = 1
        if i == iterations and fast_convergence.enabled:
            # In fast mode the final raw run must pass too. A threshold pass
            # that only releases relaxation on the final iteration is not enough.
            log_extra["status"]["converged"] = int(convergence_eligible)
        if i == iterations:
            log.info(log_header(f" Final iteration completed "))
        else:
            log.info(log_header(f" Iteration {i} completed "))
        log.info(log_header(f" Demand model convergence: Max gap: {gap['max_gap']:.5f}, Relative gap: {gap['rel_gap']:.5f} "))
        i += 1
    
    if iterations > 0 and not log_extra["status"]["converged"]:
        log.warn("Model has not converged")

    event_handler.on_simulation_complete()
    # delete emme strategy files for scenarios
    if args.del_strat_files: delete_strategy_files(emme_project_path)
    if validation is not None: save_validation(validation, results_path)

    log.info("Simulation ended.", extra=log_extra)

def delete_strategy_files(emme_project_path: str):
    dbase_path = os.path.join(os.path.dirname(emme_project_path), "database")
    filepath = os.path.join(dbase_path, "STRAT_s{}*")
    dirpath = os.path.join(dbase_path, "STRATS_s{}", "*")
    scenario_ids = range(args.first_scenario_id, args.first_scenario_id+5)
    for s in scenario_ids:
        strategy_files = glob(filepath.format(s)) + glob(dirpath.format(s))
        for f in strategy_files:
            try:
                os.remove(f)
            except:
                log.info("Not able to remove file {}.".format(f))
    log.info("Removed strategy files in {}".format(dbase_path))

def save_validation(validation: Validation, results_path: Path):
    try:
        validation.to_html(
            Path(results_path) / args.scenario_name / 'validation.html')
        validation.save_to_file(
            Path(results_path) / args.scenario_name / 'validation.pklz')
    except Exception as e:
        log.error("Error saving validation data: {}".format(e))

if __name__ == "__main__":
    # Initially read defaults from config file ("dev-config.json")
    # but allow override via command-line arguments
    config = utils.config.read_from_file()
    parser = ArgumentParser(epilog="HELMET model system entry point script.")
    parser.add_argument(
        "--version",
        action="version",
        version="helmet " + str(config.VERSION))
    # Logging
    parser.add_argument(
        "--log-level",
        choices={"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"},
        default=config.LOG_LEVEL,
    )
    parser.add_argument(
        "--log-format",
        choices={"TEXT", "JSON"},
        default=config.LOG_FORMAT,
    )
    parser.add_argument(
        "--no-archive-run",
        dest="archive_run",
        action="store_false",
        default=True,
        help="Skip the default archive of model code and forecast inputs in the scenario results folder.",
    )
    # HELMET scenario metadata
    parser.add_argument(
        "-o", "--end-assignment-only",
        action="store_true",
        default=config.END_ASSIGNMENT_ONLY,
        help="Using this flag runs only end assignment of base demand matrices.",
    )
    parser.add_argument(
        "-a", "--run-agent-simulation",
        dest="is_agent_model",
        action="store_true",
        default=config.RUN_AGENT_SIMULATION,
        help="Using this flag runs agent simulations instead of aggregate model.",
    )
    parser.add_argument(
        "-m", "--do-not-use-emme",
        action="store_true",
        default=config.DO_NOT_USE_EMME,
        help="Using this flag runs with MockAssignmentModel instead of EmmeAssignmentModel, not requiring EMME.",
    )
    parser.add_argument(
        "-s", "--separate-emme-scenarios",
        action="store_true",
        default=config.SEPARATE_EMME_SCENARIOS,
        help="Using this flag creates four new EMME scenarios and saves network time-period specific results in them.",
    )
    parser.add_argument(
        "-e", "--save-emme-matrices",
        dest="save_matrices",
        action="store_true",
        default=config.SAVE_MATRICES_IN_EMME,
        help="Using this flag saves matrices for all time periods to Emme-project Database folder.",
    )
    parser.add_argument(
        "-d", "--del-strat-files",
        action="store_true",
        default=config.DELETE_STRATEGY_FILES,
        help="Using this flag deletes strategy files from Emme-project Database folder.",
    )
    parser.add_argument(
        "-E", "--export-estimation-data",
        action="store_true",
        default=config.EXPORT_ESTIMATION_DATA,
        help="Export zone data and per purpose impedance matrices into the result folder.",
    )
    parser.add_argument(
        "--scenario-name",
        type=str,
        default=config.SCENARIO_NAME,
        help="Name of HELMET scenario. Influences result folder name and log file name."),
    parser.add_argument(
        "--results-path",
        type=str,
        default=config.RESULTS_PATH,
        help="Path to folder where result data is saved to."),
    # HELMET scenario input data
    parser.add_argument(
        "--emme-path",
        type=str,
        default=config.EMME_PROJECT_PATH,
        help="Filepath to .emp EMME-project-file"),
    parser.add_argument(
        "--first-scenario-id",
        type=int,
        default=config.FIRST_SCENARIO_ID,
        help="First (biking) scenario ID within EMME project (.emp)."),
    parser.add_argument(
        "--first-matrix-id",
        type=int,
        default=config.FIRST_MATRIX_ID,
        help="First matrix ID within EMME project (.emp). Used only if --save-emme-matrices."),
    parser.add_argument(
        "--baseline-data-path",
        type=str,
        default=config.BASELINE_DATA_PATH,
        help="Path to folder containing both baseline zonedata and -matrices (Given privately by project manager)"),
    parser.add_argument(
        "--forecast-data-path",
        type=str,
        default=config.FORECAST_DATA_PATH,
        help="Path to folder containing forecast zonedata"),
    parser.add_argument(
        "--car-growth-constant",
        type=float,
        default=0.0,
        help="Constant added to predicted car ownership density."),
    parser.add_argument(
        "--car-growth-factor",
        type=float,
        default=1.0,
        help="Factor applied to predicted car ownership density."),
    parser.add_argument(
        "--number-of-processors",
        type=int,
        default=None,
        help="Number of processors used by assignment and demand calculations."),
    parser.add_argument(
        "--iterations",
        type=int,
        default=config.ITERATION_COUNT,
        help="Maximum number of demand model iterations to run (each using re-calculated impedance from traffic and transit assignment)."),
    parser.add_argument(
        "--max-gap",
        type=float,
        default=config.MAX_GAP,
        help="Car work matrix maximum change between iterations"),
    parser.add_argument(
        "--rel-gap",
        type=float,
        default=config.REL_GAP,
        help="Car work matrix relative change between iterations"),
    parser.add_argument(
        "--fast-converge",
        action="store_true",
        default=config.FAST_CONVERGE,
        help="Use 50/50 car impedance feedback until the normal convergence thresholds first pass, then verify with raw feedback."),
    parser.add_argument(
        "--fixed-agent-seeds",
        action="store_true",
        default=config.FIXED_AGENT_SEEDS,
        help="Use fixed seeds for agent mode, destination, car use, and tour choices on every iteration."),
    parser.add_argument(
        "-t", "--use-fixed-transit-cost",
        action="store_true",
        default=config.USE_FIXED_TRANSIT_COST,
        help="Using this flag activates use of pre-calculated (fixed) transit costs."),
    parser.add_argument(
        "--strict-mode",
        action="store_true",
        default=config.STRICT_MODE,
        help="Using this flag makes the model run fail when an error occurs (especially in events processing)."),
    parser.add_argument(
        "--fixed-network",
        action="store_true",
        default=config.FIXED_NETWORK,
        help="Using this flag prevents the model from modifying the network's bus stops and slopes. Vdfs are still changed automatically. Use with caution."),
    args = parser.parse_args()

    log.initialize(args)
    log.debug("helmet_version=" + str(config.HELMET_VERSION))
    log.debug('sys.version_info=' + str(sys.version_info))
    log.debug('sys.path=' + str(sys.path))
    args_dict = vars(args)
    for key in args_dict:
        log.debug("{}={}".format(key, args_dict[key]))

    if sys.version_info.major == 3:
        main(args)
    else:
        log.error("Python version not supported, must use version 3")
