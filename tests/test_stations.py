from senegal_air_quality.stations import STATIONS


def test_seven_stations_with_unique_names_and_sensors():
    assert len(STATIONS) == 7
    assert len(set(STATIONS.values())) == 7
    assert STATIONS["Lycée Ahoune Sane de Bignona"] == 14601387
