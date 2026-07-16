"""Central configuration for the ANNA main server.

Every path and inter-service URL used by the main server is resolved here so
that nothing is hardcoded deep inside the request-handling code. Values default
to the original Windows/Apache deployment locations but can be overridden with
environment variables, which keeps the modules importable (and therefore
testable) off the production box.
"""
import os

# Directory that holds this file and the CSV assets shipped with the repo.
ASSETS_DIR = os.path.dirname(os.path.realpath(__file__))


def _asset(filename):
    return os.path.join(ASSETS_DIR, filename)


# --- Filesystem paths -------------------------------------------------------
# Approved-IP allow-list. Defaults to the sample shipped in the repo; point
# ANNA_APPROVED_IPS_CSV at your real Approved_IPs.csv in production.
APPROVED_IPS_CSV = os.getenv("ANNA_APPROVED_IPS_CSV", _asset("SampleApproved_IPs.csv"))

# Reference data used during preprocessing.
BREED_GROUPS_CSV = os.getenv("ANNA_BREED_GROUPS_CSV", _asset("Breed_group_stratification.csv"))
PROCEDURES_GROUP_CSV = os.getenv("ANNA_PROCEDURES_GROUP_CSV", _asset("Procedures_group_v5.csv"))

# Main-server application log.
LOG_PATH = os.getenv("ANNA_MAIN_LOG", "C:/Apache24/logs/anna_mainFlask.log")

# --- Inter-service classifier URLs ------------------------------------------
TOMMY_URL = os.getenv("ANNA_TOMMY_URL", "http://127.0.0.1:5001/tommy_addisons")
LEPTO_URL = os.getenv("ANNA_LEPTO_URL", "http://127.0.0.1:5002/leptospirosis")
SHUNT_URL = os.getenv("ANNA_SHUNT_URL", "http://127.0.0.1:5003/shunt")

# --- MySQL result store -----------------------------------------------------
SQL_HOST = os.getenv("ANNA_SQL_HOST", "localhost")
SQL_DATABASE = os.getenv("ANNA_SQL_DATABASE", "classifier_firstrun")
