import os
import sys
import json
import logging
from datetime import datetime


# Wrapper on top of standard Python logging interface so we can easily configure
# output of the logs in one single place. 
# Possible output targets: 
#   - stdout
#   - Log file
#   - EMME 

filename = None
_file_handler = None

def initialize(args):
    # JSON logger for communicating with UI
    logger = logging.getLogger()
    global _file_handler
    if _file_handler is not None:
        logger.removeHandler(_file_handler)
        _file_handler.close()
        _file_handler = None
    numeric_level = getattr(logging, args.log_level, 20)
    if args.log_format == 'JSON':
        jsonFormat = logging.Formatter('%(json)s')
        streamHandler = logging.StreamHandler(sys.stderr)
        streamHandler.flush = sys.stderr.flush
        streamHandler.setFormatter(jsonFormat)
        streamHandler.setLevel(logging.DEBUG) # always debug to pass everything to UI
        logger.addHandler(streamHandler)
    else:
        logging.basicConfig(
            level=numeric_level, stream=sys.stdout, 
            format='%(asctime)s [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',)
    # Keep one log file per model run.
    file = args.scenario_name + ".log"
    result_dir = os.path.join(args.results_path, args.scenario_name)
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
    global filename
    filename = os.path.join(result_dir, file)
    if os.path.exists(filename):
        timestamp = datetime.fromtimestamp(os.path.getmtime(filename)).strftime(
            "%Y-%m-%d_%H-%M")
        archive_base = os.path.join(result_dir, f"{args.scenario_name}_{timestamp}")
        archive = archive_base + ".log"
        number = 2
        while os.path.exists(archive):
            archive = f"{archive_base}_{number}.log"
            number += 1
        os.rename(filename, archive)
    fileFormat = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s', '%Y-%m-%d %H:%M:%S')
    _file_handler = logging.FileHandler(filename)
    _file_handler.setFormatter(fileFormat)
    _file_handler.setLevel(numeric_level)
    logger.addHandler(_file_handler)
    logger.setLevel(logging.DEBUG) # this has to match the lowest for different levels to work?

def debug(msg, *args, **kwargs):
    json = json_entry(msg, "DEBUG", *args, **kwargs)
    logging.getLogger().debug(msg, *args, extra=json)

def info(msg, *args, **kwargs):
    json = json_entry(msg, "INFO", *args, **kwargs)
    logging.getLogger().info(msg, *args, extra=json)
    
def warn(msg, *args, **kwargs):
    json = json_entry(msg, "WARN", *args, **kwargs)
    logging.getLogger().warning(msg, *args, extra=json)

def error(msg, exception=None, *args, **kwargs):
    print_stacktrace = exception is not None
    json = json_entry(msg, "ERROR", *args, **kwargs)
    logging.getLogger().error(msg, exc_info=print_stacktrace, *args, extra=json)

def json_entry(msg, level, *args, **kwargs):
    entry = { "message": msg, "level": level }
    if (kwargs.get("extra") is not None):
        entry.update(kwargs.get("extra"))
    return { "json": json.dumps(entry) }
