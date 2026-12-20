"""Second-order anisotropy: math Section 13 and plans/anisotropy-1.md. Synthetic files only."""

import numpy as np
import pytest

from dmi_pipeline import manifest, spiral
from dmi_pipeline.__main__ import main
from dmi_pipeline.realized import incar, numbers
from tests.test_spiral import INCAR, finish, material
from tests.test_symmetry import fege

K_C = -0.03                                             # meV per site, easy axis z
K = K_C * (np.diag([0, 0, 1.0]) - np.eye(3) / 3)


def anisotropy_tree(path, job, out):
    """dmi aniso on BFO, finished with the energies of K on a large constant; eV per cell of two sites."""
    assert main(["aniso", str(path), "--job", str(job), "--out", str(out)]) == 0
    energies = {}
    for name in spiral.run_names(out):
        m = np.array(manifest.load(out / name / "config.json")["direction"])
        energies[name] = -50.0 + 2e-3 * m @ K @ m
        finish(out / name, energy=energies[name], rotate_deg=0)
    return energies


def test_anisotropy_tree(tmp_path, capsys):
    path, job, out = material(tmp_path, incar_text=INCAR + "LSORBIT = F\nLSPIRAL = T\n"), tmp_path / "job.sh", tmp_path / "aniso"
    energies = anisotropy_tree(path, job, out)
    lines = capsys.readouterr().out.splitlines()
    assert {"override LSORBIT: INCAR has F; using T", "remove LSPIRAL: INCAR has T", "remove ENINI: INCAR has 500"} <= set(lines)
    assert list(energies) == ["m1", "m2", "m3", "m4", "m5"]                   # p_A + 3
    tags, half = incar(out / "m4" / "INCAR"), np.sqrt(0.5)
    assert (tags["LSORBIT"], tags["LAMBDA"], tags["I_CONSTRAINED_M"], tags["ENCUT"]) == ("T", "0", "1", "600")
    assert not set(tags) & {"LSPIRAL", "QSPIRAL", "LZEROZ", "ENINI", "LDUMPCOCC_POST"}
    lab = numbers(tags["MAGMOM"]).reshape(-1, 3)                              # m4 = (y + z)/sqrt(2), signs +-
    assert np.allclose(lab[[2, 3]], [(0, 4 * half, 4 * half), (0, -4 * half, -4 * half)]) and not lab[[0, 1, 4]].any()

    def refit(code):
        assert main(["aniso-fit", str(out)]) == code
        return manifest.load(out / "anisotropy.json")
    report = refit(0)
    assert np.allclose(report["K"]["value"], K, atol=1e-8) and report["K_c"]["value"] == pytest.approx(K_C)
    assert report["span"]["value"] == pytest.approx(abs(K_C)) and not report["checks"]["A4"]["warning"]

    # One fault per check fails that check only. A dropped run leaves a fit, marked failed.
    for fault, name, check in (({"rotate_deg": 5}, "m2", "A2"), ({"reversed_site": True}, "m3", "A3"),
                               ({"second_scale": 1.05}, "m5", "A3")):
        finish(out / name, energy=energies[name], **{"rotate_deg": 0, **fault})
        report = refit(1)
        assert [key for key, c in report["checks"].items() if not c["passed"]] == [check]
        assert report["failures"][0].startswith(f"{name} {check}") and np.allclose(report["K"]["value"], K, atol=1e-8)
        finish(out / name, energy=energies[name], rotate_deg=0)
    # Of the span, on the polar-axis m1: its leverage 5/7 hides most of a fault from the plain residual.
    for shift, code in ((0.20, 1), (0.07, 0)):
        finish(out / "m1", energy=energies["m1"] + 2e-3 * shift * abs(K_C), rotate_deg=0)
        report = refit(code)
        a4 = report["checks"]["A4"]
        assert report["runs"]["m1"]["leverage"] == pytest.approx(5 / 7)
        assert a4["run"] == "m1" and a4["passed"] is (code == 0) and a4["warning"] is (code == 0)

    # A roundoff column is an unsampled coefficient: monoclinic about z allows K_xy, which the first
    # seven directions never sample, and rotations built from a lattice leave 1e-17 there, not 0.
    assert spiral.rank_value(np.array([[1, 1e-17], [1, 0], [2, 1e-17]])) == 0

    # Cubic: no second-order anisotropy, so nothing is written.
    cubic = material(tmp_path, "sites = [1, 2, 3, 4]\nsigns = [1, 1, 1, 1]\nmoments = [1, 1, 1, 1]\nt = [0.01, 0.02, 0.03]\n",
                     structure=fege())
    assert main(["aniso", str(cubic), "--job", str(job), "--out", str(tmp_path / "none")]) == 0
    assert "vanishes by symmetry" in capsys.readouterr().out and not (tmp_path / "none").exists()
