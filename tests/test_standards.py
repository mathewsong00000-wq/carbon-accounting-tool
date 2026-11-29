"""Checks for the standards registry (citations and calculation governance)."""
from rcat import standards


def test_core_standards_present():
    for key in ("iso14040", "iso14044", "iso14025", "iso15686",
                "en15804", "en15978", "ghgp_scope2", "pcaf"):
        assert key in standards.STANDARDS


def test_citation_has_code_and_issuer():
    c = standards.cite("en15978")
    assert "EN 15978:2011" in c
    assert "CEN" in c


def test_embodied_governed_by_building_lca_standards():
    govs = {s.code.split(":")[0].split(" (")[0] for s in standards.governing("embodied_carbon")}
    assert "EN 15978" in govs
    assert "ISO 15686-1" in govs
    assert "EN 15804" in govs


def test_scope2_and_financed_governance():
    assert any("GHG Protocol" in s.code for s in standards.governing("scope2"))
    assert any("PCAF" in s.code for s in standards.governing("financed_emissions"))


def test_bibliography_covers_registry():
    assert len(standards.bibliography()) == len(standards.STANDARDS)
