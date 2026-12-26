"""Verify dbt build evidence and inference/ground-truth lineage separation."""

import json
from pathlib import Path


def main() -> None:
    target = Path("dbt/target")
    manifest = json.loads((target / "manifest.json").read_text())
    results = json.loads((target / "run_results.json").read_text())
    catalog = json.loads((target / "catalog.json").read_text())
    parents = manifest["parent_map"]

    def ancestors(node: str) -> set[str]:
        found = set()
        pending = list(parents.get(node, []))
        while pending:
            parent = pending.pop()
            if parent not in found:
                found.add(parent)
                pending.extend(parents.get(parent, []))
        return found

    for name in ["mart_engine_health", "fact_engine_cycles", "fact_sensor_measurements"]:
        upstream = ancestors("model.aero_warehouse." + name)
        assert "source.aero_warehouse.silver.labels" not in upstream
        assert "model.aero_warehouse.fact_rul_ground_truth" not in upstream
    assert len(catalog["nodes"]) >= 16
    assert all(r["status"] in {"success", "pass"} for r in results["results"])
    print("Catalog, build results and inference/ground-truth lineage separation verified")


if __name__ == "__main__":
    main()
