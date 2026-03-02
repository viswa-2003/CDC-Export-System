import pytest
import requests
import time

class TestSimple:
    \"\"\"Simple tests that should work\"\"\"
    
    def setup_method(self):
        self.base_url = \"http://localhost:8080\"
        self.consumer_id = f\"simple-{int(time.time())}\"
    
    def test_1_health(self):
        response = requests.get(f\"{self.base_url}/health\")
        assert response.status_code == 200
        data = response.json()
        assert data[\"status\"] == \"ok\"
        print(\"✓ Health check passed\")
    
    def test_2_full_export(self):
        headers = {\"X-Consumer-ID\": self.consumer_id}
        response = requests.post(
            f\"{self.base_url}/exports/full\",
            headers=headers
        )
        assert response.status_code == 202
        data = response.json()
        assert \"jobId\" in data
        print(\"✓ Full export triggered\")
    
    def test_3_incremental_export(self):
        headers = {\"X-Consumer-ID\": self.consumer_id}
        response = requests.post(
            f\"{self.base_url}/exports/incremental\",
            headers=headers
        )
        assert response.status_code == 202
        print(\"✓ Incremental export triggered\")
    
    def test_4_delta_export(self):
        headers = {\"X-Consumer-ID\": self.consumer_id}
        response = requests.post(
            f\"{self.base_url}/exports/delta\",
            headers=headers
        )
        assert response.status_code == 202
        print(\"✓ Delta export triggered\")
    
    def test_5_watermark(self):
        headers = {\"X-Consumer-ID\": self.consumer_id}
        response = requests.get(
            f\"{self.base_url}/exports/watermark\",
            headers=headers
        )
        assert response.status_code == 404
        print(\"✓ Watermark check passed (404)\")
    
    def test_6_error_handling(self):
        response = requests.post(f\"{self.base_url}/exports/full\")
        assert response.status_code == 422
        print(\"✓ Error handling works\")
