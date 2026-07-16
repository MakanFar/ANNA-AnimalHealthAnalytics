# ANNA MAIN FLASK SCRIPT APP
# UC DAVIS
# School of Veterinary Medicine
# Start of Imports

from flask import Flask, request, abort

import logging
import os
import sys
import time
import json
import functools
import pandas as pd
from random import randint

# START TIME OF FLASK
time_sys = time.perf_counter()

app = Flask(__name__)

# Import Individual functions required in ANNA.
# The assets directory holds the config, helpers and supplemental function modules.
sys.path.append("C:/Apache24/anna_main/assets")
import anna_config
from anna_mainFlaskHelpers import tommypy, leptospirosis, shunt  # ML classifier entry points
from anna_mainFlaskSupplementalFunc import get_patient_id_n_date

# Set Current Working Directory:
current_dir = os.path.dirname(os.path.realpath(__file__))
sys.path.append(current_dir)

## ANNA System Logs
logger2 = logging.getLogger(__name__)
logger2.setLevel(logging.DEBUG)
ch = logging.FileHandler(anna_config.LOG_PATH)
ch.setFormatter(logging.Formatter('%(asctime)s ; %(levelname)s ; %(name)s ; %(threadName)s ; %(message)s'))
logger2.addHandler(ch)


# Initializing ANNA
user_ip_csv = pd.read_csv(anna_config.APPROVED_IPS_CSV)  # override path via ANNA_APPROVED_IPS_CSV
app.config['UserIPs'] = user_ip_csv
logger2.info('Loaded Approved IP List.')
lepto_bool = True
tommy_bool = True
shunt_bool = True
initialize_time = time.perf_counter()
logger2.info('Finished ANNA Initialization. Time used: {} seconds.'.format(round(initialize_time - time_sys, 4)))


# --- Shared request plumbing ------------------------------------------------
def approved_ip_guard(app_route, is_enabled):
    """Decorator: gate a route behind the enabled flag and the approved-IP list.

    The wrapped view is called as ``view(sessionid, app_route)`` so every handler
    gets a unique session id and its route label without repeating the
    boilerplate. ``is_enabled`` is a zero-arg callable so the current flag value
    is read on each request.
    """
    def decorator(view):
        @functools.wraps(view)
        def wrapper(*args, **kwargs):
            if not is_enabled():
                abort(503)
            sessionid = randint(100001, 999999)
            real_ip = request.environ.get('HTTP_X_FORWARDED_FOR')
            logger2.info('Session {} - {}: Client IP: {} connection incoming.'.format(sessionid, app_route, real_ip))
            user_ip_csv = app.config['UserIPs']
            user_ip_list = list(user_ip_csv['IP'])
            if real_ip not in user_ip_list:
                logger2.info('Session {} - {}: Client IP {} not recognized. Abort Connection.'.format(sessionid, app_route, real_ip))
                abort(403)
            username = user_ip_csv['User'].iloc[user_ip_list.index(real_ip)]
            logger2.info('Session {} - {}: Client IP {} connection approved. User: {}'.format(sessionid, app_route, real_ip, username))
            return view(sessionid, app_route, *args, **kwargs)
        return wrapper
    return decorator


def extract_patient_id_and_date(sessionid, app_route):
    """Pull PatientID/TestDate from a POST JSON body or GET query string."""
    if request.method == "POST":
        try:
            patient_id, date = get_patient_id_n_date(request.json)
            logger2.info('Session {} - {}: PatientID: {}, Test Date: {}'.format(sessionid, app_route, patient_id, date))
        except Exception:
            patient_id = None
            date = None
            logger2.debug('Session {} - {}: Unable to fetch date-specific data.'.format(sessionid, app_route))
    else:
        try:
            patient_id = request.args.get('PatientNum')
            date = request.args.get('TestDate')
            logger2.info('Session {} - {}: PatientID: {}, Test Date: {}'.format(sessionid, app_route, patient_id, date))
        except Exception:
            patient_id = None
            date = None
            logger2.debug('Session {} - {}: Unable to fetch date-specific data.'.format(sessionid, app_route))
    return patient_id, date


def run_classifier(classifier, sessionid, app_route):
    """Extract inputs, run a classifier entry point, log timing, return JSON."""
    logger2.info('Session {} - {}: Classifier started.'.format(sessionid, app_route))
    time_start = time.perf_counter()
    patient_id, date = extract_patient_id_and_date(sessionid, app_route)
    data_return = classifier(patient_id, date, sessionid, app_route)
    time_end = time.perf_counter()
    logger2.info('Session {} - {}: {}.'.format(sessionid, app_route, data_return))
    logger2.info('Session {} - {}: Request Ended - Total Time Used: {}s.'.format(sessionid, app_route, round(time_end - time_start, 4)))
    return json.dumps(data_return)


# ANNA URL Constructs
# Each route dispatches to a separate classifier Flask server.

# Leptospirosis
@app.route('/ml_classifier_run/leptospirosis', methods=["GET", 'POST'])
@approved_ip_guard('Lepto_Flask', lambda: lepto_bool)
def leptospirosis_classifier_flask(sessionid, app_route):
    return run_classifier(leptospirosis, sessionid, app_route)


# TommyPy (Addison's)
@app.route('/ml_classifier_run/tommy_addisons', methods=['GET', 'POST'])
@approved_ip_guard('TommyPy_Flask', lambda: tommy_bool)
def tommy_addisons_flask(sessionid, app_route):
    return run_classifier(tommypy, sessionid, app_route)


# A Date-Specific Shunt Classifier
@app.route('/ml_classifier_run/shunt', methods=['GET', 'POST'])
@approved_ip_guard('Shunt_Flask', lambda: shunt_bool)
def shunt_flask(sessionid, app_route):
    return run_classifier(shunt, sessionid, app_route)
