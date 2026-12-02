"""
BuildMate — Experimental Random Forest Challenger & AI Model Lab API Tests
"""
import json
import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient

from experiments.performance_prediction import service as perf_service_mod
from src.api.main import app

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "experiments" / "performance_prediction" / "models"


class ChallengerModelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_challenger_artifacts_and_metadata_exist(self):
        for fname in [
            "challenger_cpu_rf_pipeline.joblib",
            "challenger_gpu_rf_pipeline.joblib",
            "cpu_rf_model_metadata.json",
            "gpu_rf_model_metadata.json",
            "best_cpu_pipeline.joblib",
            "best_gpu_pipeline.joblib",
        ]:
            self.assertTrue((MODELS_DIR / fname).is_file(), f"Missing model artifact: {fname}")

        cpu_rf = json.loads((MODELS_DIR / "cpu_rf_model_metadata.json").read_text(encoding="utf-8"))
        gpu_rf = json.loads((MODELS_DIR / "gpu_rf_model_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(cpu_rf["status"], "experimental")
        self.assertFalse(cpu_rf["is_active_production"])
        self.assertEqual(cpu_rf["dataset"]["sample_count"], 208)
        self.assertEqual(gpu_rf["status"], "experimental")
        self.assertFalse(gpu_rf["is_active_production"])
        self.assertEqual(gpu_rf["dataset"]["sample_count"], 96)

    def test_02_api_ml_models_exposes_production_and_experimental(self):
        resp = self.client.get("/api/ml/models")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertTrue(data["cpu"]["available"])
        self.assertTrue(data["cpu"]["is_active_production"])
        self.assertTrue(data["gpu"]["available"])
        self.assertTrue(data["gpu"]["is_active_production"])

        self.assertTrue(data["experimental"]["cpu"]["available"])
        self.assertEqual(data["experimental"]["cpu"]["status"], "experimental")
        self.assertFalse(data["experimental"]["cpu"]["is_active_production"])

        self.assertTrue(data["experimental"]["gpu"]["available"])
        self.assertEqual(data["experimental"]["gpu"]["status"], "experimental")
        self.assertFalse(data["experimental"]["gpu"]["is_active_production"])

        self.assertIn("Ridge Regression", data["active_production_models"]["cpu"])
        self.assertIn("Ridge Regression", data["active_production_models"]["gpu"])

    def test_03_startup_and_recommendations_work_without_experimental_artifacts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_dir = Path(tmpdir)
            with patch.object(perf_service_mod, "CPU_RF_MODEL_PATH", missing_dir / "missing_cpu_rf.joblib"), \
                 patch.object(perf_service_mod, "GPU_RF_MODEL_PATH", missing_dir / "missing_gpu_rf.joblib"), \
                 patch.object(perf_service_mod, "CPU_RF_METADATA_PATH", missing_dir / "missing_cpu_rf.json"), \
                 patch.object(perf_service_mod, "GPU_RF_METADATA_PATH", missing_dir / "missing_gpu_rf.json"):
                health_resp = self.client.get("/api/health")
                self.assertEqual(health_resp.status_code, 200)
                self.assertTrue(health_resp.json()["models"]["cpu_model_available"])
                self.assertTrue(health_resp.json()["models"]["gpu_model_available"])

                models_resp = self.client.get("/api/ml/models")
                self.assertEqual(models_resp.status_code, 200)
                models_data = models_resp.json()
                self.assertFalse(models_data["experimental"]["cpu"]["available"])
                self.assertEqual(models_data["experimental"]["cpu"]["status"], "unavailable")
                self.assertFalse(models_data["experimental"]["gpu"]["available"])
                self.assertEqual(models_data["experimental"]["gpu"]["status"], "unavailable")
                self.assertTrue(models_data["cpu"]["is_active_production"])
                self.assertTrue(models_data["gpu"]["is_active_production"])

                build_resp = self.client.post("/api/build/recommend", json={"usage": "Gaming", "budget": 75000})
                self.assertEqual(build_resp.status_code, 200)
                self.assertGreaterEqual(len(build_resp.json()["nodes"]), 8)

                upgrade_resp = self.client.post(
                    "/api/upgrade/recommend",
                    json={
                        "existing": {
                            "cpu": "AMD Ryzen 5 3600",
                            "gpu": "GTX 1660 Super",
                            "motherboard": "MSI B450 TOMAHAWK",
                            "ram": "16GB DDR4",
                            "psu": "550W",
                        },
                        "budget": 35000,
                        "goal": "Better Gaming Performance",
                    },
                )
                self.assertEqual(upgrade_resp.status_code, 200)
                upgrade_nodes = upgrade_resp.json()["nodes"]
                self.assertGreaterEqual(len(upgrade_nodes), 6)
                self.assertTrue(
                    any(
                        (n.get("data") or {}).get("mlPrediction", {}).get("status") == "success"
                        for n in upgrade_nodes
                    )
                )
