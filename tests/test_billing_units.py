"""Run with python3 -m unittest discover -s tests."""

import json
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "billing-units.json").read_text())
CATALOG = json.loads((ROOT / "pricing.json").read_text(), parse_float=Decimal)


class BillingUnitsTest(unittest.TestCase):
    def test_transcription_layouts(self):
        self.assertEqual(CONTRACT["schema_version"], CATALOG["schema_version"])
        self.assertEqual(CONTRACT["currency"], "USD")
        speech = CONTRACT["audio_transcription"]
        legacy = {"input": 2.5, "output": 10, "estimated_cost": 0.006}
        split = {
            "audio_input": 6,
            "text_input": 2.5,
            "text_output": 10,
            "estimated_cost": 0.006,
        }
        self.assertEqual(set(legacy), set(speech["layouts"]["legacy"]))
        self.assertEqual(set(split), set(speech["layouts"]["split"]))
        self.assertEqual(
            speech["legacy_to_split"], {"input": "text_input", "output": "text_output"}
        )
        for key in legacy.keys() | split.keys():
            unit = "per_minute" if key == "estimated_cost" else "per_1m_tokens"
            self.assertEqual(speech["units"][key], unit)
        self.assertFalse(speech["estimate_additive"])

    def test_catalog_fields_have_units(self):
        for model in CATALOG["models"].values():
            if model["pricing_type"] != CONTRACT["pricing_type"]:
                continue
            with self.subTest(model=model["model"]):
                rule = CONTRACT[model["category"]]
                for bucket, prices in model["prices"][CONTRACT["tier"]].items():
                    self.assertLessEqual(prices.keys(), rule["units"].keys())
                    if model["category"] == "audio_transcription":
                        layouts = rule["buckets"][bucket]
                        self.assertIn(
                            set(prices), [set(rule["layouts"][k]) for k in layouts]
                        )
                    else:
                        self.assertEqual(bucket, rule["bucket"])
                        if "session_billing" in model:
                            billing = model["session_billing"]
                            self.assertEqual(
                                billing["version"], rule["session_billing_version"]
                            )
                            for key in (
                                "billing_increment_seconds",
                                "standby_requires",
                            ):
                                self.assertEqual(billing[key], rule[key])
                            self.assertEqual(
                                prices[rule["active_audio_alias"]],
                                prices["active_rate"],
                            )

    def test_inclusive_video_and_paused_webrtc(self):
        live = CONTRACT["realtime_audio"]
        self.assertEqual(
            live["standby_requires"], {"transport": "webrtc", "inference": "paused"}
        )
        video = live["active_audio_and_video_rate"]
        self.assertEqual(
            video["requires"], {"inference": "active", "caller_sharing_video": True}
        )
        self.assertEqual(video["includes"], "active_rate")
        self.assertEqual(video["unknown_video_duration"], "exact_cost_unavailable")
        self.assertEqual(set(live["units"].values()), {"per_minute"})
        rates = {
            "active_rate": Decimal("0.05"),
            "active_audio_and_video_rate": Decimal("0.07"),
            "standby_rate": Decimal("0.02"),
        }
        for audio, shared, paused, expected in [
            (60, 60, 0, "0.12"),
            (60, 60, 30, "0.13"),
            (30, 0, 30, "0.035"),
        ]:
            cost = (
                audio * rates[video["includes"]]
                + shared * rates["active_audio_and_video_rate"]
                + paused * rates["standby_rate"]
            ) / 60
            self.assertEqual(cost, Decimal(expected))
