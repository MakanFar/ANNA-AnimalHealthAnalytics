"""Unit tests for the pure preprocessing helpers in the ANNA main server.

These cover the data-cleaning functions that turn raw EHR XML/lab strings into
model-ready numbers. They intentionally avoid anything that needs MySQL, the
classifier Flask servers, or the production filesystem.
"""
import datetime

import numpy as np
import pandas as pd
import pytest

import anna_mainFlaskSupplementalFunc as sf


# --- get_patient_id_n_date --------------------------------------------------
def test_get_patient_id_n_date_extracts_fields():
    patient_id, date = sf.get_patient_id_n_date({"patientId": "P123", "date": "2024-01-15"})
    assert patient_id == "P123"
    assert date == "2024-01-15"


def test_get_patient_id_n_date_missing_key_raises():
    with pytest.raises(KeyError):
        sf.get_patient_id_n_date({"patientId": "P123"})


# --- failed_prediction_* shapes ---------------------------------------------
def test_failed_prediction_leptospirosis_shape():
    result = sf.failed_prediction_leptospirosis()
    assert len(result) == 8
    prediction = result[0]
    assert prediction == [-1]


def test_failed_prediction_tommy_addisons_shape():
    prediction, testid_cbc, testid_chem, timestamp = sf.failed_prediction_tommy_addisons()
    assert prediction == [-1]
    assert testid_cbc == ["NA"]
    assert testid_chem == ["NA"]
    assert timestamp == ["NA"]


# --- convert_ua_for_lepto_clf -----------------------------------------------
@pytest.mark.parametrize(
    "value,expected",
    [
        (None, None),
        ("neg", 0),
        ("Negative", 0),
        ("0", 0),
        ("25", 1),
        ("75", 2),
        ("300", 3),
        ("999", 4),
        ("not-a-number", None),
    ],
)
def test_convert_urine_glucose(value, expected):
    assert sf.convert_ua_for_lepto_clf(value, "Urine Glucose") == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, None),
        ("neg", 0),
        ("0", 0),
        ("50", 1),
        ("90", 2),
        ("120", 3),
        ("200", 4),
    ],
)
def test_convert_urine_protein(value, expected):
    assert sf.convert_ua_for_lepto_clf(value, "Urine Protein") == expected


# --- df_merge_string_clean --------------------------------------------------
def test_df_merge_string_clean_strips_non_numeric():
    df = pd.DataFrame({"BUN": ["12.3", "H 8.5", "<3", "nan"]})
    out = sf.df_merge_string_clean(df)
    assert out["BUN"].iloc[0] == pytest.approx(12.3)
    assert out["BUN"].iloc[1] == pytest.approx(8.5)
    assert out["BUN"].iloc[2] == pytest.approx(3.0)
    assert np.isnan(out["BUN"].iloc[3])


def test_df_merge_string_clean_handles_multiple_dots():
    # A value with a flag letter and two dots ("H 1.2.3") is stripped to
    # "1.2.3" and then collapsed to a single decimal point -> 1.23.
    df = pd.DataFrame({"Creatinine": ["H 1.2.3"]})
    out = sf.df_merge_string_clean(df)
    assert out["Creatinine"].iloc[0] == pytest.approx(1.23)


def test_df_merge_string_clean_ignores_unlisted_columns():
    df = pd.DataFrame({"NotANumericVar": ["abc", "def"]})
    out = sf.df_merge_string_clean(df)
    # Column is untouched because it is not in the numeric var list.
    assert list(out["NotANumericVar"]) == ["abc", "def"]


# --- divergent_var_rename ---------------------------------------------------
def test_divergent_var_rename_maps_alias_to_default():
    df = pd.DataFrame({"CALCIUMx": [10.1], "Basophils": [0.2]})
    out = sf.divergent_var_rename(df)
    assert "Calcium" in out.columns
    assert "Baso" in out.columns
    assert "CALCIUMx" not in out.columns


def test_divergent_var_rename_prefers_existing_value_on_collision():
    # When both alias and default exist, the default value wins where present.
    df = pd.DataFrame({"CALCIUMx": [np.nan], "Calcium": [9.9]})
    out = sf.divergent_var_rename(df)
    assert out["Calcium"].iloc[0] == pytest.approx(9.9)


# --- xml_to_df_anna ---------------------------------------------------------
def test_xml_to_df_anna_renames_and_parses_date():
    xml = (
        "<root>"
        "<item><Patient>P1</Patient><Lab>T1</Lab><Date>01Jan20</Date>"
        "<Report_Status>Final</Report_Status></item>"
        "</root>"
    )
    df = sf.xml_to_df_anna(xml)
    assert "PatientID" in df.columns  # Patient -> PatientID
    assert "TestID" in df.columns  # Lab -> TestID
    assert df["PatientID"].iloc[0] == "P1"
    assert df["Date"].iloc[0] == datetime.date(2020, 1, 1)


def test_xml_to_df_anna_filters_non_final_reports():
    xml = (
        "<root>"
        "<item><Patient>P1</Patient><Lab>T1</Lab><Report_Status>Final</Report_Status></item>"
        "<item><Patient>P2</Patient><Lab>T2</Lab><Report_Status>Preliminary</Report_Status></item>"
        "</root>"
    )
    df = sf.xml_to_df_anna(xml)
    assert list(df["PatientID"]) == ["P1"]
