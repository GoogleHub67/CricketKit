"""Cross-language golden-vector checks for delivery aggregation."""

import csv
from pathlib import Path

from cricketkit.scoring import Delivery, Extras


def test_shared_delivery_golden_vectors() -> None:
    fixture = Path(__file__).parent / "fixtures" / "golden" / "delivery_vectors.csv"
    with fixture.open(encoding="utf-8", newline="") as stream:
        for vector in csv.DictReader(stream):
            delivery = Delivery(
                batter_runs=int(vector["batter_runs"]),
                extras=Extras(
                    wides=int(vector["wides"]),
                    no_balls=int(vector["no_balls"]),
                    byes=int(vector["byes"]),
                    leg_byes=int(vector["leg_byes"]),
                    penalty_runs=int(vector["penalty_runs"]),
                ),
                wicket=vector["wicket"].lower() == "true",
            )
            assert delivery.total_runs == int(vector["expected_runs"]), vector["name"]
            assert int(delivery.is_legal) == int(vector["expected_legal_balls"]), vector["name"]
            assert int(delivery.wicket) == int(vector["expected_wickets"]), vector["name"]
