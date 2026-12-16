from pathlib import Path

import pandas as pd
import pytest
import yaml

from experiments.analyze import summarize
from experiments.run import jobs, run_one
from experiments.verify import verify


def test_small_grid(tmp_path):
    config = yaml.safe_load(Path("configs/exp1.yaml").read_text())
    config.update(servers=[1], mu=[1], rho=[.8], warmup=100, repetitions=3,
                  observations_by_rho={.8: 1000})
    runs = pd.DataFrame(run_one(task) for task in jobs(config, tmp_path))
    assert len(runs) == 3
    assert runs.trace.nunique() == 3
    assert runs.later_response.notna().all()
    assert (runs.end-runs.begin == 1250).all()
    summary = summarize(runs).set_index("metric")
    assert summary.loc["response", "theory"] == pytest.approx(5)
    assert summary.loc["response", "half_width"] == pytest.approx(
        4.30265273 * runs.response.std() / 3**.5)
    with pytest.raises(ValueError, match="replications"):
        summarize(pd.concat([runs, runs]))


@pytest.mark.parametrize("key,value", [("rho", [1]), ("servers", [1, 1]),
                                       ("repetitions", 1), ("warmup", -1)])
def test_grid_validation(key, value):
    config = yaml.safe_load(Path("configs/exp1.yaml").read_text())
    config[key] = value
    with pytest.raises(ValueError):
        list(jobs(config, Path(".")))


def test_digest(tmp_path):
    (tmp_path / "config.yaml").write_text("modified")
    (tmp_path / "manifest.json").write_text('{"config_sha256":"invalid"}')
    with pytest.raises(ValueError, match="digest"):
        verify(tmp_path)
