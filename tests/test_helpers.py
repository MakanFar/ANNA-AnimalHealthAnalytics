"""Unit tests for the main-server classifier entry points that don't require
the downstream Flask servers or MySQL."""
import anna_mainFlaskHelpers as helpers


def test_shunt_returns_unavailable_without_raising():
    # The previous revision referenced undefined ``shunt_anna_mini`` and always
    # raised NameError. The stub must now return a well-formed JSON-able dict.
    result = helpers.shunt(patient_id="P1", date="2024-01-15", sessionid=1, app_route="Shunt_Flask")
    assert result["shuntResult"] == [-1]
    assert "error" in result
    assert set(result["testIDs"]) == {"TestID_cbc", "TestID_chem"}


def test_tommypy_no_data_degrades_gracefully():
    # With no patient_id/date, tommypy must NOT raise NameError on an unbound
    # ``time_fetch`` (a bug that surfaced as a 500 on GET without params); it
    # should return the -1 "unavailable" result.
    result = helpers.tommypy(patient_id=None, date=None, sessionid=1, app_route="TommyPy_Flask")
    assert result["tommyResult"] == [-1]


def test_leptospirosis_no_data_degrades_gracefully():
    # Same unbound-variable class of bug for ``result_dict`` / ``time_fetch``.
    result = helpers.leptospirosis(patient_id=None, date=None, sessionid=1, app_route="Lepto_Flask")
    assert result["leptoResult"] == [-1]
