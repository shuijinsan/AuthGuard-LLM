import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent / "practice_rebuild"))
import web_app


class WebFailureTests(unittest.TestCase):
    def post_detection(self, failure):
        with patch.object(web_app, "detect_code", side_effect=failure) as detector:
            response = web_app.app.test_client().post(
                "/",
                data={
                    "source": (io.BytesIO(b"def example():\n    return 1\n"), "sample.py"),
                    "mode": "invariant",
                    "profile": "web_common",
                    "action": "detect",
                },
                content_type="multipart/form-data",
            )
        detector.assert_called_once()
        return response

    def test_model_timeout_shows_service_error(self):
        with self.assertLogs(web_app.app.logger, level="ERROR"):
            response = self.post_detection(TimeoutError("simulated timeout"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("模型服务调用失败", response.get_data(as_text=True))

    def test_invalid_model_result_shows_validation_error(self):
        response = self.post_detection(ValueError("模型结果缺少有效字段：severity"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("模型结果缺少有效字段", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
