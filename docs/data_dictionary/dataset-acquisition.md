# Official NASA C-MAPSS acquisition

Start at the [NASA Prognostics Center of Excellence repository](https://www.nasa.gov/content/prognostics-center-of-excellence-data-set-repository/) and locate **Turbofan Engine Degradation Simulation Data Set**, the original C-MAPSS collection with FD001–FD004. Follow NASA's current download instructions and preserve its readme and citation. Do not substitute N-CMAPSS or the aircraft simulator software package. If NASA access is unavailable, record the limitation and request an authorized copy; do not silently use an unofficial mirror.

Download manually into `data/bronze/cmapss/` and retain the original archive unchanged. Extract FD001 into a separate subdirectory, preserving `train_FD001.txt`, `test_FD001.txt`, `RUL_FD001.txt` and the dataset readme. Record the exact source URL, UTC acquisition time, archive SHA-256, filenames and subset in a local manifest. Python's hashlib or `shasum -a 256` can compute the checksum. No dataset was downloaded during Milestone 1. Milestone 2 adds automated acquisition via the NASA ProgPy-referenced Zenodo source; see fd001.md.

The measurement files contain whitespace-separated engine ID, cycle, three operating settings and 21 sensor values. RUL labels describe the remaining cycles after each test trajectory endpoint, in the documented engine order. Validate against the supplied readme before ingestion. Preserve original units and document sensor meanings from the source rather than guessing.

NASA C-MAPSS is simulation-generated degradation data, not operational aircraft observations. Test fixtures must be explicitly marked artificial and cannot be reported as NASA results. Never commit dataset files. FD002–FD004 will reuse subset-aware contracts in later milestones.
