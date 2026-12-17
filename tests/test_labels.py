import numpy as np

from ml.labels import frost_risk_night as f


def test_threshold_inclusive():
    assert f(4.0, 10, 5, t_thresh=4, cloud_max=30, wind_max=10)
    assert not f(4.01, 10, 5, t_thresh=4, cloud_max=30, wind_max=10)


def test_cloud_and_wind_boundaries():
    assert f(1, 30, 10, t_thresh=4, cloud_max=30, wind_max=10)
    assert not f(1, 30.1, 10, t_thresh=4, cloud_max=30, wind_max=10)
    assert not f(1, 30, 10.1, t_thresh=4, cloud_max=30, wind_max=10)


def test_condition_can_be_dropped():
    assert f(1, 100, 50, t_thresh=4, cloud_max=None, wind_max=None)


def test_nan_is_false():
    assert not f(np.nan, 0, 0)
    assert not f(1, np.nan, 0)
    assert not f(1, 0, np.nan)
    assert f(1, np.nan, np.nan, t_thresh=4, cloud_max=None, wind_max=None)


def test_arrays():
    out = f(np.array([0, 5, np.nan, 2.0]), np.array([0, 0, 0, 80]), np.array([1, 1, 1, 1]), 4, 30, 10)
    assert out.tolist() == [True, False, False, False]
