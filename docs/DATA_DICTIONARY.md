# BuildWise-AI — Data Dictionary & Dataset Consolidation Reference

## 1. Canonical Production Datasets

| Dataset | Cardinality / Relationship | Records | Purpose | Primary Key |
| --- | --- | ---: | --- | --- |
| `data/components.csv` | Catalog entity | 1,072 | Production desktop PC hardware specifications across 8 categories (`CPU`, `GPU`, `Motherboard`, `RAM`, `Storage`, `PSU`, `Case`, `Cooler`) eligible for new purchases (`136` excluded records archived under `archive/catalog_excluded/`) | `component_id` |
| `data/component_market_status.csv` | 1:1 with `components.csv` | 1,072 | Lifecycle (`987 ACTIVE`, `85 UNKNOWN`) and Indian retail eligibility (`1,072 VERIFIED_INDIAN_LISTING`) | `component_id` |
| `data/prices.csv` | Many:1 to `components.csv` | 1,131 | Dated Indian retailer observations & structured planning estimates (`price_inr`, `seller`, `availability`, `price_type`, `source_url`, `checked_at`) across `1,072` unique components (`100.0%` coverage) | `price_id` |
| `data/benchmarks.csv` | Many:1 to `components.csv` | 235 | Empirical Cinebench R23 (`139` operational CPU + `41` archived in `archive/catalog_excluded/benchmarks_excluded.csv`) and 3DMark Time Spy (`96` GPU) scores with provenance URLs | `benchmark_id` |
| `data/system_workload_benchmarks.csv` | Many:2 (`cpu_component_id`, `gpu_component_id`) | Schema header (0 fabricated rows) | Validated schema for real end-to-end paired system workload benchmarks | `benchmark_id` |

## 2. Canonical ML Specification & Training Datasets

| Dataset | Records | Purpose | Generator Script |
| --- | ---: | --- | --- |
| `data/ml/gpu_specifications_v1.csv` | 168 unique GPUs | Unified wide canonical GPU technical specifications, silicon die/architecture family groupings (`base_die_group_id`, `sku_group_id`), and HTTPS verification provenance | [consolidate_gpu_specs.py](../scripts/ml/consolidate_gpu_specs.py) |
| `data/ml/cpu_benchmark_expansion_v1.csv` | 28 CPUs | Verified external Cinebench R23 CPU benchmark records expanding socket/architecture generalization (`LGA1851`, `AM5`, `sTR5`, etc.) | Phase 25 curated research |
| `experiments/performance_prediction/data/cpu_training_dataset.csv` | 208 rows | Derived leak-free CPU training matrix across `11` socket groups (`180` catalog + `28` expansion) | [dataset_preparation.py](../experiments/performance_prediction/dataset_preparation.py) |
| `experiments/performance_prediction/data/gpu_training_dataset.csv` | 96 rows | Derived leak-free GPU training matrix across `38` physical silicon die groups (`96` benchmarked catalog GPUs) | [dataset_preparation.py](../experiments/performance_prediction/dataset_preparation.py) |

## 3. Phase 29 Consolidation Evaluations

1. **`gpu_feature_enrichment_v1.csv` + `gpu_family_groups_v1.csv` -> Consolidated (`data/ml/gpu_specifications_v1.csv`):**
   - Both files covered the exact same `168` GPUs (`0` GPUs had multiple provenance URLs across features), forced redundant `verified_value`/`value` coalescing, and required two CSV reads + runtime pivoting in `service.py` and `dataset_preparation.py`.
   - Merging them into wide canonical `data/ml/gpu_specifications_v1.csv` preserves all `40` spec, grouping, and provenance columns while reproducing the exact byte-for-byte `gpu_training_dataset.csv` SHA-256 (`8a82001a3beb13cc2946eba4821de2c39a3694e2121020cedba9e58bec805184`). Originals are preserved in `archive/legacy_datasets/`.
2. **`components.csv` + `component_market_status.csv` -> Preserved Separate 1:1 Tables:**
   - `components.csv` stores operational hardware identity and technical `specs_json` (`271c817f...`).
   - `component_market_status.csv` stores mutable lifecycle and Indian retail observation evidence checked at different dates. Keeping them 1:1 separated avoids mixing volatile retail status into immutable hardware definitions (`archive/catalog_excluded/` preserves the `136` excluded records for Upgrade Mode baselines and bit-exact ML dataset reproducibility).
3. **`prices.csv`, `benchmarks.csv`, `system_workload_benchmarks.csv` -> Preserved Separate:**
   - Each encodes a distinct one-to-many or paired relationship (multiple retail sellers/timestamps per component vs multiple benchmark suites vs paired CPU+GPU system tests).

## 4. Legacy ML Files Retained for Backward Test Compatibility

`data/ml/cpu_benchmark_training_v1.csv`, `data/ml/cpu_family_groups.csv`, `data/ml/cpu_feature_enrichment_v1.csv`, `data/ml/cpu_feature_provenance.csv` (`55` CPUs) and `models/experimental/` remain strictly isolated for legacy unit suite `tests/test_cpu_ml_regression.py` (`experiments/cpu_benchmark_regression/`) and are never used by production inference.
