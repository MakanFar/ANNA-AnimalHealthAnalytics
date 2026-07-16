# ANNA — AI Animal Health Analytics with Electronic Health Record Data

A Python-based computational server that links **veterinary Electronic Health Record (EHR) data** to **machine-learning (ML) classifiers**, so trained diagnostic models can be run automatically against real patient lab data.

**School of Veterinary Medicine, University of California, Davis**

Authors: Chun Yin (Kelvin) Kong, Picasso Vasquez, Makan Farhoodimoghadam, Chris Brandt, Titus C. Brown, Krystle L. Reagan, Allison Zwingenberger, Stefan M. Keller

License: [GNU Affero General Public License v3.0](LICENSE) · Last update: July 16 2026

---

## Table of Contents
* [Introduction](#introduction)
* [Architecture](#architecture)
* [Publications](#publications)
* [Software Requirements](#software-requirements)
* [Installation](#installation)
* [Configuration](#configuration)
* [API Reference](#api-reference)
* [Repository Structure](#repository-structure)
* [Development](#development)
* [ML Classifiers](#ml-classifiers)
* [License](#license)

## Introduction

ANNA is the computational infrastructure that makes trained veterinary ML classifiers usable inside a clinical workflow. A client (the hospital EHR / VMACS) sends a patient identifier and a date to the **ANNA main server**; ANNA fetches the relevant laboratory results, preprocesses them into the exact feature format each model expects, dispatches them to the appropriate **classifier server**, records the first-run prediction in a database, and returns a JSON result.

This repository contains the source code for the main server and the three classifier servers. The reference deployment runs on **Windows Server** behind **Apache HTTP Server** via **mod_wsgi**, with results stored in **MySQL**.

## Architecture

ANNA is split into one *main* server and one *satellite* Flask server per classifier. The main server is the only public entry point; the satellites listen on localhost and only ever receive already-preprocessed feature frames.

```mermaid
flowchart LR
    EHR["EHR / VMACS client"] -->|"PatientID + Date"| Main["ANNA Main Server<br/>(Apache + mod_wsgi)"]
    Main -->|"fetch lab XML"| VMACS[("VMACS query API")]
    Main -->|"features"| Tommy["TommyPy Flask<br/>:5001"]
    Main -->|"features"| Lepto["Lepto Flask<br/>:5002"]
    Main -->|"features"| Shunt["Shunt Flask<br/>:5003"]
    Tommy -->|"prediction"| Main
    Lepto -->|"prediction"| Main
    Shunt -->|"prediction"| Main
    Main -->|"first-run results"| DB[("MySQL<br/>classifier_firstrun")]
    Main -->|"JSON result"| EHR
```

| Server | Folder | Role |
| --- | --- | --- |
| Main | `Apache24/anna_main` | Auth, data fetch, preprocessing, dispatch, DB writes |
| TommyPy (Addison's) | `Apache24_Tommy/anna_tommypy` | Runs the Addison's classifier (MATLAB Runtime) |
| Leptospirosis | `Apache24_Lepto/anna_lepto` | Runs the leptospirosis SVM classifier |
| Portosystemic Shunt | `Apache24_Shunt/anna_shunt` | Runs the PSS / subtype classifier (XGBoost) |

## Publications

A technical paper describing the ANNA computational infrastructure is available as an arXiv preprint:

- **Enhancing AI Accessibility in Veterinary Medicine: Linking Classifiers and Electronic Health Records**
- DOI: [10.48550/arXiv.2410.14625](https://doi.org/10.48550/arXiv.2410.14625)

## Software Requirements

Our implementation targets machines running **Windows Server**. The exact software and package versions differ if the host runs a different operating system.

- Python 3.7 **and** 3.9
- miniconda
- Apache HTTP Server
- MySQL Community Server (GPL) 8.4.2 LTS
- MySQL Workbench (optional GUI for the MySQL server)
- MATLAB Runtime R2019b (v9.7) — required by the TommyPy classifier
- The Python packages listed in the requirement files (see [Installation](#installation))

**Why two Python versions?** Python 3.9 runs the main server and the leptospirosis server. Python 3.7 runs the TommyPy server, whose legacy MATLAB-generated package needs the older interpreter; we use miniconda to manage that environment.

## Installation

> All installation steps below should be performed with administrative privileges.

### 1. Python
Download and install Python 3.7 and Python 3.9 from the official site.

### 2. miniconda
Download and install miniconda from the official site (used to manage the TommyPy 3.7 environment).

### 3. Apache HTTP Server
1. Download the Apache HTTP Server source.
2. Extract it into each folder starting with `Apache24`.
3. Edit each Apache configuration file. Change:
   ```
   Define SRVROOT <path>
   Listen <port>
   ServerAdmin <email>        # optional
   ```
   Add:
   ```
   LoadFile "<Python .dll path>"
   LoadModule wsgi_module "<Python mod_wsgi.pyd path>"
   WSGIPythonHome "<Python virtual-environment path>"
   WSGIApplicationGroup %{GLOBAL}
   ```
4. Install each Apache server as a Windows NT service. **Each service needs a distinct name**, e.g. `Apache2.4` (main), `Apache24_Lepto`, `Apache24_Tommy`, `Apache24_Shunt`.

### 4. MySQL Community Server
1. Install MySQL Community Server (GPL) 8.4.2 LTS (and, optionally, MySQL Workbench).
2. Create a `classifier_firstrun` database with the `leptospirosis_firstrun` and `tommypy_firstrun` result tables.
3. Create at least two non-`root` SQL users with appropriately scoped privileges.

> The default MySQL port is used.

### 5. MATLAB Runtime
1. Install MATLAB Runtime R2019b.
2. Set a Windows system environment variable `MCR_CACHE_ROOT` = `C:\MATLAB Cache`.

### 6. Python Packages
- `requirements-main.txt` — ANNA main server and leptospirosis server.
- `requirements-tommypy.txt` — TommyPy conda environment. TommyPy itself requires a separate install; see the [original repo](https://github.com/krystlereagan/Tommy).

```sh
pip install -r requirements-main.txt
```

## Configuration

Paths, service URLs and credentials are read from environment variables so nothing is hardcoded in the request-handling code. Sensible defaults (matching the reference Windows deployment) are defined in [`anna_config.py`](Apache24/anna_main/assets/anna_config.py); override any of them as needed.

| Variable | Purpose | Default |
| --- | --- | --- |
| `ANNA_APPROVED_IPS_CSV` | Approved-IP allow-list CSV (`User,IP` columns) | bundled `SampleApproved_IPs.csv` |
| `ANNA_BREED_GROUPS_CSV` | Breed → AKC group reference | bundled `Breed_group_stratification.csv` |
| `ANNA_PROCEDURES_GROUP_CSV` | Procedure-code → group mapping | bundled `Procedures_group_v5.csv` |
| `ANNA_MAIN_LOG` | Main-server log file | `C:/Apache24/logs/anna_mainFlask.log` |
| `ANNA_TOMMY_URL` | TommyPy Flask endpoint | `http://127.0.0.1:5001/tommy_addisons` |
| `ANNA_LEPTO_URL` | Lepto Flask endpoint | `http://127.0.0.1:5002/leptospirosis` |
| `ANNA_SHUNT_URL` | Shunt Flask endpoint | `http://127.0.0.1:5003/shunt` |
| `ANNA_SQL_HOST` / `ANNA_SQL_DATABASE` | MySQL result store | `localhost` / `classifier_firstrun` |
| `ANNA_FULL_SQL_USERNAME` / `ANNA_FULL_SQL_PASSWORD` | MySQL credentials | *(required, no default)* |
| `QUERY_TO_CBC_DATABASE[_DATE_RANGED]` | VMACS CBC query URL templates | *(required)* |
| `QUERY_TO_CHEMISTRY[_DATE_RANGED]` | VMACS chemistry/UA query URL templates | *(required)* |
| `QUERY_TO_MICROBIOLOGY` / `QUERY_TO_IMMUNOLOGY` | VMACS micro/immuno query URL templates | *(required)* |
| `LEPTO_CLASSIFIER_DIR` | Directory of the lepto model files | the `lepto-classifier/` folder |

> **Security note.** Access control currently relies on an IP allow-list read from `HTTP_X_FORWARDED_FOR`. That header is client-supplied, so Apache must be configured to set/overwrite it, and the main↔classifier hop is plain HTTP on localhost. For a system handling patient data, treat the network boundary as part of the trust model and consider a shared secret between services.

## API Reference

All public endpoints live on the **main server** and require the caller's IP to appear in the approved-IP list.

| Endpoint | Methods | Classifier |
| --- | --- | --- |
| `/ml_classifier_run/leptospirosis` | GET, POST | Leptospirosis |
| `/ml_classifier_run/tommy_addisons` | GET, POST | Addison's (TommyPy) |
| `/ml_classifier_run/shunt` | GET, POST | Portosystemic shunt |

**Request** — supply the patient id and test date either as a JSON body (POST) or query parameters (GET):

```http
POST /ml_classifier_run/leptospirosis
Content-Type: application/json

{ "patientId": "123456", "date": "2024-05-01" }
```

```http
GET /ml_classifier_run/leptospirosis?PatientNum=123456&TestDate=2024-05-01
```

**Response** — JSON containing the prediction, the first-run timestamp, and the lab Test IDs the prediction was based on. A prediction of `-1` is the sentinel for "could not produce a result" (no data, wrong species, preprocessing failure, etc.):

```json
{
  "leptoResult": [0],
  "classifierFirstRunDateTime": ["2024/05/01-14:03:22"],
  "testIDs": {
    "TestID_cbc": ["..."], "TestID_chem": ["..."], "TestID_ua": ["..."],
    "TestID_leptoMAT": ["NoTest"], "TestID_leptoPCR": ["NoTest"], "TestID_leptoLF": ["NoTest"]
  }
}
```

**Status codes:** `403` — IP not in the allow-list · `503` — that classifier is disabled.

> **Note on `/shunt`:** the main-server data-fetch + preprocessing glue for the shunt classifier is not yet implemented, so the endpoint returns an explicit "unavailable" result (`shuntResult: [-1]` with an `error` field) rather than a prediction. The shunt classifier server itself works when fed a prepared feature frame directly — see [`anna_shuntFlask.py`](Apache24_Shunt/anna_shunt/apps/scripts/anna_shuntFlask.py).

### Internal classifier servers

These run on localhost and are called only by the main server. Each takes a JSON-serialized dataframe and returns predictions.

| Server | Endpoint | Returns |
| --- | --- | --- |
| TommyPy | `POST http://127.0.0.1:5001/tommy_addisons` | list of ints (`-1` on missing data) |
| Lepto | `POST http://127.0.0.1:5002/leptospirosis` | list of ints (`-1` on failure) |
| Shunt | `POST http://127.0.0.1:5003/shunt` | list of `{probability, prediction, prediction_label}` |

## Repository Structure

```
ANNA-AnimalHealthAnalytics
├── Apache24/                 # ANNA main server
│   └── anna_main/
│       ├── apps/
│       │   ├── scripts/            # anna_mainFlask.py (Flask app)
│       │   └── wsgi_scripts/       # anna_wsgi.wsgi
│       └── assets/                 # config, helpers, supplemental functions, CSVs
├── Apache24_Lepto/           # Leptospirosis classifier server
│   └── anna_lepto/{apps,assets}    # assets/lepto-classifier holds the model
├── Apache24_Tommy/           # Addison's (TommyPy) classifier server
│   └── anna_tommypy/{apps,assets}
├── Apache24_Shunt/           # Portosystemic shunt classifier server
│   └── anna_shunt/{apps,assets}    # assets/pss_classification holds the model
├── tests/                    # unit tests for the pure preprocessing helpers
├── resources/                # SOP for onboarding new classifiers
├── requirements-main.txt     # main + lepto server dependencies
├── requirements-tommypy.txt  # TommyPy conda environment
├── requirements-dev.txt      # test/lint dependencies
├── pyproject.toml            # project metadata, ruff + pytest config
├── LICENSE                   # GNU AGPL v3
└── README.md
```

## Development

The pure preprocessing helpers are covered by a small unit-test suite that runs without the production Windows/Apache/MySQL stack.

```sh
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

ruff check .        # lint (pyflakes + syntax errors)
pytest -q           # run the tests
```

Both run automatically on every push and pull request via [GitHub Actions](.github/workflows/ci.yml).

## ML Classifiers

### Leptospirosis Classifier
Reagan KL, Deng S, Sheng J, Sebastian J, Wang Z, Huebner SN, et al. Use of machine-learning algorithms to aid in the early detection of leptospirosis in dogs. *J Vet Diagn Invest.* 2022;34:612–21. <https://doi.org/10.1177/10406387221096781>

[Original GitHub repo](https://github.com/sf-deng/lepto-classifier) · [Publication](https://doi.org/10.1177%2F10406387221096781)

### Addison's Classifier (TommyPy)
Reagan KL, Reagan BA, Gilor C. Machine learning algorithm as a diagnostic tool for hypoadrenocorticism in dogs. *Domest Anim Endocrinol.* 2020;72:106396. <https://doi.org/10.1016/j.domaniend.2019.106396>

[Original GitHub repo](https://github.com/krystlereagan/Tommy) · [Publication](https://www.sciencedirect.com/science/article/abs/pii/S0739724019300748?via%3Dihub)

### Portosystemic Shunt Classifier
Farhoodimoghadam M, Reagan KL, Zwingenberger AL. Diagnosis and classification of portosystemic shunts: a machine learning retrospective case-control study. *Front Vet Sci.* 2024;11:1291318. <https://doi.org/10.3389/fvets.2024.1291318>

[Original GitHub repo](https://github.com/MakanFar/pss_classification) · [Publication](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11024426/)

## License

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU Affero General Public License** as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.
