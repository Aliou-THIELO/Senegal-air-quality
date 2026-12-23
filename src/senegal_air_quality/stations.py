"""The stations of the project: exact OpenAQ name and PM2.5 sensor id."""

# Ids read from the OpenAQ API on 2026-12-23. If a sensor is replaced, update its id here.
STATIONS: dict[str, int] = {
    "Hôpital de la paix de Ziguinchor": 14601357,
    "Lycée Djignabo de Ziguinchor": 14601367,
    "Cem Boucotte Sud de Ziguinchor": 14601372,
    "Lycée Ahoune Sane de Bignona": 14601387,
    "Université Amadou Mahtar Mbow (UAM)": 14668795,
    "Thiès, Lycée Malick sy": 14908683,
    "Hôpital Youssou Mbarguane de Rufisque": 14908978,
}
