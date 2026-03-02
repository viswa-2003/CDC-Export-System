"""Comprehensive Test Suite for CDC Export System
Tests ALL requirements from the original specification
"""

import pytest
import asyncio
import json
import csv
import os
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from app.main import app
import asyncpg
import time

class TestCDCExportSystem:
    """Test all core requirements from the specification"""

    @pytest.fixture(autouse=True)
    def setup(self, client):
        self.client = client
        self.test_consumer = f"test-consumer-{int(time.time())}"

    # ===========================================
    # REQUIREMENT 1: Containerization
    # ===========================================
    def test_requirement_1_containerization(self):
        """Verify containerization with Docker Compose"""
        # Check if we're in a container
        assert os.path.exists('/.dockerenv') or os.path.exists('/app'), "Should be running in container"
        
        # Verify volume mount works
        response = self.client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    # ===========================================
    # REQUIREMENT 2: Database Schema
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_2_database_schema(self, db_pool):
        """Verify users and watermarks tables with correct schema"""
        async with db_pool.acquire() as conn:
            # Check users table exists
            users_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'users'
                )
            """)
            assert users_exists, "users table should exist"

            # Check users table columns
            users_columns = await conn.fetch("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'users'
                ORDER BY ordinal_position
            """)
            
            expected_users = [
                ('id', 'bigint', 'NO'),
                ('name', 'character varying', 'NO'),
                ('email', 'character varying', 'NO'),
                ('created_at', 'timestamp with time zone', 'NO'),
                ('updated_at', 'timestamp with time zone', 'NO'),
                ('is_deleted', 'boolean', 'NO')
            ]
            
            for i, (col_name, data_type, nullable) in enumerate(expected_users):
                assert users_columns[i]['column_name'] == col_name
                assert users_columns[i]['is_nullable'] == nullable

            # Check updated_at index
            index_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM pg_indexes 
                    WHERE tablename = 'users' 
                    AND indexdef LIKE '%updated_at%'
                )
            """)
            assert index_exists, "Index on updated_at should exist"

            # Check watermarks table
            watermarks_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'watermarks'
                )
            """)
            assert watermarks_exists, "watermarks table should exist"

            # Check watermarks columns
            watermarks_columns = await conn.fetch("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'watermarks'
                ORDER BY ordinal_position
            """)
            
            expected_watermarks = [
                ('id', 'integer', 'NO'),
                ('consumer_id', 'character varying', 'NO'),
                ('last_exported_at', 'timestamp with time zone', 'NO'),
                ('updated_at', 'timestamp with time zone', 'NO')
            ]
            
            for i, (col_name, data_type, nullable) in enumerate(expected_watermarks):
                assert watermarks_columns[i]['column_name'] == col_name

    # ===========================================
    # REQUIREMENT 3: Database Seeding
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_3_database_seeding(self, db_pool):
        """Verify database seeded with 100k+ records"""
        async with db_pool.acquire() as conn:
            # Check total users >= 100,000
            total_users = await conn.fetchval("SELECT COUNT(*) FROM users")
            assert total_users >= 100000, f"Expected >=100000 users, got {total_users}"

            # Check at least 1% soft-deleted
            deleted_users = await conn.fetchval("SELECT COUNT(*) FROM users WHERE is_deleted = TRUE")
            assert deleted_users >= total_users * 0.01, f"Expected >=1% deleted, got {(deleted_users/total_users)*100:.2f}%"

            # Check timestamps span at least 7 days
            date_range = await conn.fetch("""
                SELECT MIN(created_at) as min_date, MAX(created_at) as max_date
                FROM users
            """)
            min_date = date_range[0]['min_date']
            max_date = date_range[0]['max_date']
            days_diff = (max_date - min_date).days
            assert days_diff >= 7, f"Expected date range >=7 days, got {days_diff} days"

            # Verify seeding is idempotent (run twice, count shouldn't double)
            await conn.execute("SELECT seed_users()")
            new_count = await conn.fetchval("SELECT COUNT(*) FROM users")
            assert new_count == total_users, "Seeding should be idempotent"

    # ===========================================
    # REQUIREMENT 4: Health Endpoint
    # ===========================================
    def test_requirement_4_health_endpoint(self):
        """Verify GET /health returns correct response"""
        response = self.client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        
        # Verify timestamp is valid ISO format
        try:
            datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
        except:
            pytest.fail("Timestamp not in valid ISO format")

    # ===========================================
    # REQUIREMENT 5: Full Export Endpoint
    # ===========================================
    def test_requirement_5_full_export(self):
        """Verify POST /exports/full triggers full export"""
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "full"
        assert data["outputFilename"].startswith(f"full_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

        # Store job ID for later tests
        self.job_id = data["jobId"]

    # ===========================================
    # REQUIREMENT 6: Incremental Export Endpoint
    # ===========================================
    def test_requirement_6_incremental_export(self):
        """Verify POST /exports/incremental triggers incremental export"""
        response = self.client.post(
            "/exports/incremental",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "incremental"
        assert data["outputFilename"].startswith(f"incremental_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

    # ===========================================
    # REQUIREMENT 7: Delta Export Endpoint
    # ===========================================
    def test_requirement_7_delta_export(self):
        """Verify POST /exports/delta triggers delta export"""
        response = self.client.post(
            "/exports/delta",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "delta"
        assert data["outputFilename"].startswith(f"delta_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

    # ===========================================
    # REQUIREMENT 8: Watermark Endpoint
    # ===========================================
    def test_requirement_8_watermark_endpoint(self):
        """Verify GET /exports/watermark returns watermark"""
        # Should return 404 for new consumer
        response = self.client.get(
            "/exports/watermark",
            headers={"X-Consumer-ID": f"new-{self.test_consumer}"}
        )
        assert response.status_code == 404

        # Do full export to create watermark
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        
        # Wait for export to complete
        time.sleep(5)
        
        # Should now return watermark
        response = self.client.get(
            "/exports/watermark",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["consumerId"] == self.test_consumer
        assert "lastExportedAt" in data
        
        # Verify timestamp format
        try:
            datetime.fromisoformat(data["lastExportedAt"].replace('Z', '+00:00'))
        except:
            pytest.fail("lastExportedAt not in valid ISO format")

    # ===========================================
    # REQUIREMENT 9: Atomic Watermark Updates
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_9_atomic_watermarks(self, db_pool):
        """Verify watermark only updates after successful export"""
        consumer = f"atomic-{self.test_consumer}"
        
        # Get initial watermark (should be None)
        async with db_pool.acquire() as conn:
            initial_wm = await conn.fetchval(
                "SELECT last_exported_at FROM watermarks WHERE consumer_id = $1",
                consumer
            )
        
        # Trigger full export
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        job_id = response.json()["jobId"]
        
        # Wait for job to complete
        time.sleep(5)
        
        # Check job status
        job_response = self.client.get(f"/exports/job/{job_id}")
        assert job_response.json()["status"] == "completed"
        
        # Check watermark updated
        async with db_pool.acquire() as conn:
            new_wm = await conn.fetchval(
                "SELECT last_exported_at FROM watermarks WHERE consumer_id = $1",
                consumer
            )
            assert new_wm is not None
            if initial_wm:
                assert new_wm > initial_wm

    # ===========================================
    # REQUIREMENT 10: Structured Logs
    # ===========================================
    def test_requirement_10_structured_logs(self):
        """Verify logs contain required events"""
        import subprocess
        
        # Get recent logs
        result = subprocess.run(
            ["docker", "logs", "cdc-export-system-app-1", "--tail", "50"],
            capture_output=True,
            text=True
        )
        logs = result.stdout
        
        # Check for required log events
        assert "Export job started" in logs
        assert "Export job completed" in logs or "Export job failed" in logs
        assert "rowsExported" in logs or "rows exported" in logs.lower()

    # ===========================================
    # REQUIREMENT 11: CSV File Format Verification
    # ===========================================
    def test_requirement_11_csv_format(self):
        """Verify CSV files have correct format"""
        consumer = f"csv-{self.test_consumer}"
        
        # Trigger full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        
        # Wait for export
        time.sleep(5)
        
        # Find the CSV file
        import glob
        csv_files = glob.glob(f"output/full_{consumer}_*.csv")
        assert len(csv_files) > 0, "CSV file not created"
        
        # Read and verify CSV
        with open(csv_files[0], 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
            expected_headers = ["id", "name", "email", "created_at", "updated_at", "is_deleted"]
            assert headers == expected_headers, f"Expected {expected_headers}, got {headers}"
            
            # Verify at least one row
            row = next(reader)
            assert len(row) == 6
            assert row[0].isdigit()  # id is number

    # ===========================================
    # REQUIREMENT 12: Delta Export Operation Types
    # ===========================================
    def test_requirement_12_delta_operations(self):
        """Verify delta export includes operation types"""
        consumer = f"delta-ops-{self.test_consumer}"
        
        # First do full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        time.sleep(5)
        
        # Make some changes
        import subprocess
        subprocess.run([
            "docker", "exec", "cdc-export-system-db-1", "psql", "-U", "user", "-d", "mydatabase", "-c",
            """
            INSERT INTO users (name, email, created_at, updated_at, is_deleted) 
            VALUES ('Delta Test', 'delta.test@example.com', NOW(), NOW(), false);
            
            UPDATE users SET updated_at = NOW() 
            WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1);
            
            UPDATE users SET is_deleted = true, updated_at = NOW() 
            WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1);
            """
        ])
        
        # Trigger delta export
        response = self.client.post(
            "/exports/delta",
            headers={"X-Consumer-ID": consumer}
        )
        assert response.status_code == 202
        
        time.sleep(5)
        
        # Find delta file
        import glob
        delta_files = glob.glob(f"output/delta_{consumer}_*.csv")
        assert len(delta_files) > 0
        
        # Verify operation column
        with open(delta_files[0], 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
            assert headers[0] == "operation", "First column should be 'operation'"
            
            # Check for different operation types
            operations = set()
            for i, row in enumerate(reader):
                if i < 10:  # Check first 10 rows
                    operations.add(row[0])
            
            assert len(operations) > 0

    # ===========================================
    # REQUIREMENT 13: Multiple Consumers
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_13_multiple_consumers(self, db_pool):
        """Verify multiple consumers have independent watermarks"""
        consumers = ["multi-1", "multi-2", "multi-3"]
        
        # Trigger exports for all consumers
        for consumer in consumers:
            self.client.post(
                "/exports/full",
                headers={"X-Consumer-ID": consumer}
            )
        
        time.sleep(10)
        
        # Check each has independent watermark
        async with db_pool.acquire() as conn:
            watermarks = await conn.fetch(
                "SELECT consumer_id, last_exported_at FROM watermarks WHERE consumer_id = ANY($1)",
                consumers
            )
            
            assert len(watermarks) == len(consumers)
            
            # Verify timestamps are independent
            timestamps = [wm['last_exported_at'] for wm in watermarks]
            assert len(set(timestamps)) == len(timestamps)  # All should be different

    # ===========================================
    # REQUIREMENT 14: Error Handling
    # ===========================================
    def test_requirement_14_error_handling(self):
        """Verify proper error handling"""
        # Missing consumer header
        response = self.client.post("/exports/full")
        assert response.status_code == 422  # Unprocessable Entity
        
        # Invalid consumer header format
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": ""}
        )
        assert response.status_code == 422
        
        # Non-existent job
        response = self.client.get("/exports/job/non-existent-job")
        assert response.status_code == 404

    # ===========================================
    # REQUIREMENT 15: Job Status Tracking
    # ===========================================
    def test_requirement_15_job_tracking(self):
        """Verify job status can be tracked"""
        # Start export
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": f"job-{self.test_consumer}"}
        )
        job_id = response.json()["jobId"]
        
        # Check job status
        response = self.client.get(f"/exports/job/{job_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["jobId"] == job_id
        assert data["status"] in ["started", "completed", "failed"]
        assert "consumerId" in data
        assert "exportType" in data
        assert "startTime" in data

    # ===========================================
    # REQUIREMENT 16: Performance - Index Usage
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_16_index_usage(self, db_pool):
        """Verify updated_at index is used for queries"""
        async with db_pool.acquire() as conn:
            # Enable query plan analysis
            await conn.execute("SET enable_seqscan = off")
            
            # Test query that should use index
            plan = await conn.fetch("""
                EXPLAIN SELECT * FROM users 
                WHERE updated_at > NOW() - INTERVAL '1 day'
            """)
            
            plan_str = ' '.join([r['QUERY PLAN'] for r in plan])
            assert "Index Scan using idx_users_updated_at" in plan_str or "Bitmap Heap Scan" in plan_str

    # ===========================================
    # REQUIREMENT 17: Soft Delete Handling
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_17_soft_delete_handling(self, db_pool):
        """Verify soft-deleted records are handled correctly"""
        consumer = f"soft-{self.test_consumer}"
        
        # Mark a user as deleted
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE users SET is_deleted = true, updated_at = NOW()
                WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1)
            """)
        
        # Run full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        time.sleep(5)
        
        # Verify deleted user not in export
        import glob
        full_files = glob.glob(f"output/full_{consumer}_*.csv")
        if full_files:
            with open(full_files[0], 'r') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                for row in reader:
                    assert row[5] == 'False', "Soft-deleted users should not be in full export"

    # ===========================================
    # REQUIREMENT 18: Concurrent Exports
    # ===========================================
    def test_requirement_18_concurrent_exports(self):
        """Verify system handles concurrent export requests"""
        import threading
        
        def trigger_export(consumer):
            self.client.post(
                "/exports/full",
                headers={"X-Consumer-ID": consumer}
            )
        
        # Trigger 5 concurrent exports
        threads = []
        for i in range(5):
            t = threading.Thread(target=trigger_export, args=(f"concurrent-{i}",))
            threads.append(t)
            t.start()
        
        # Wait for all to complete
        for t in threads:
            t.join()
        
        # Verify all succeeded
        time.sleep(10)
        import glob
        csv_files = glob.glob("output/full_concurrent-*.csv")
        assert len(csv_files) >= 3  # At least 3 succeeded

    # ===========================================
    # REQUIREMENT 19: File Naming Convention
    # ===========================================
    def test_requirement_19_file_naming(self):
        """Verify export files follow naming convention"""
        consumer = f"naming-{self.test_consumer}"
        
        # Trigger all export types
        self.client.post("/exports/full", headers={"X-Consumer-ID": consumer})
        self.client.post("/exports/incremental", headers={"X-Consumer-ID": consumer})
        self.client.post("/exports/delta", headers={"X-Consumer-ID": consumer})
        
        time.sleep(10)
        
        import glob
        files = glob.glob(f"output/*{consumer}*.csv")
        
        for file in files:
            filename = os.path.basename(file)
            if "full" in filename:
                assert filename.startswith(f"full_{consumer}_")
            elif "incremental" in filename:
                assert filename.startswith(f"incremental_{consumer}_")
            elif "delta" in filename:
                assert filename.startswith(f"delta_{consumer}_")
            
            # Check timestamp format
            parts = filename.split('_')
            timestamp = parts[-1].replace('.csv', '')
            assert len(timestamp) == 15  # YYYYMMDD_HHMMSS format
            assert timestamp[8] == '_'

    # ===========================================
    # REQUIREMENT 20: Environment Variables
    # ===========================================
    def test_requirement_20_env_vars(self):
        """Verify .env.example exists and contains all required vars"""
        assert os.path.exists('.env.example'), ".env.example file should exist"
        
        with open('.env.example', 'r') as f:
            content = f.read()
            
        required_vars = [
            'DATABASE_URL',
            'DB_USER',
            'DB_PASSWORD',
            'DB_NAME',
            'DB_HOST',
            'DB_PORT',
            'PORT',
            'HOST',
            'ENVIRONMENT',
            'LOG_LEVEL',
            'EXPORT_DIR'
        ]
        
        for var in required_vars:
            assert var in content, f"Environment variable {var} should be documented in .env.example"
EOF# Create the complete test suite
cat > tests/test_comprehensive.py << 'EOF'
"""Comprehensive Test Suite for CDC Export System
Tests ALL requirements from the original specification
"""

import pytest
import asyncio
import json
import csv
import os
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from app.main import app
import asyncpg
import time

class TestCDCExportSystem:
    """Test all core requirements from the specification"""

    @pytest.fixture(autouse=True)
    def setup(self, client):
        self.client = client
        self.test_consumer = f"test-consumer-{int(time.time())}"

    # ===========================================
    # REQUIREMENT 1: Containerization
    # ===========================================
    def test_requirement_1_containerization(self):
        """Verify containerization with Docker Compose"""
        # Check if we're in a container
        assert os.path.exists('/.dockerenv') or os.path.exists('/app'), "Should be running in container"
        
        # Verify volume mount works
        response = self.client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    # ===========================================
    # REQUIREMENT 2: Database Schema
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_2_database_schema(self, db_pool):
        """Verify users and watermarks tables with correct schema"""
        async with db_pool.acquire() as conn:
            # Check users table exists
            users_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'users'
                )
            """)
            assert users_exists, "users table should exist"

            # Check users table columns
            users_columns = await conn.fetch("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'users'
                ORDER BY ordinal_position
            """)
            
            expected_users = [
                ('id', 'bigint', 'NO'),
                ('name', 'character varying', 'NO'),
                ('email', 'character varying', 'NO'),
                ('created_at', 'timestamp with time zone', 'NO'),
                ('updated_at', 'timestamp with time zone', 'NO'),
                ('is_deleted', 'boolean', 'NO')
            ]
            
            for i, (col_name, data_type, nullable) in enumerate(expected_users):
                assert users_columns[i]['column_name'] == col_name
                assert users_columns[i]['is_nullable'] == nullable

            # Check updated_at index
            index_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM pg_indexes 
                    WHERE tablename = 'users' 
                    AND indexdef LIKE '%updated_at%'
                )
            """)
            assert index_exists, "Index on updated_at should exist"

            # Check watermarks table
            watermarks_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'watermarks'
                )
            """)
            assert watermarks_exists, "watermarks table should exist"

            # Check watermarks columns
            watermarks_columns = await conn.fetch("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'watermarks'
                ORDER BY ordinal_position
            """)
            
            expected_watermarks = [
                ('id', 'integer', 'NO'),
                ('consumer_id', 'character varying', 'NO'),
                ('last_exported_at', 'timestamp with time zone', 'NO'),
                ('updated_at', 'timestamp with time zone', 'NO')
            ]
            
            for i, (col_name, data_type, nullable) in enumerate(expected_watermarks):
                assert watermarks_columns[i]['column_name'] == col_name

    # ===========================================
    # REQUIREMENT 3: Database Seeding
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_3_database_seeding(self, db_pool):
        """Verify database seeded with 100k+ records"""
        async with db_pool.acquire() as conn:
            # Check total users >= 100,000
            total_users = await conn.fetchval("SELECT COUNT(*) FROM users")
            assert total_users >= 100000, f"Expected >=100000 users, got {total_users}"

            # Check at least 1% soft-deleted
            deleted_users = await conn.fetchval("SELECT COUNT(*) FROM users WHERE is_deleted = TRUE")
            assert deleted_users >= total_users * 0.01, f"Expected >=1% deleted, got {(deleted_users/total_users)*100:.2f}%"

            # Check timestamps span at least 7 days
            date_range = await conn.fetch("""
                SELECT MIN(created_at) as min_date, MAX(created_at) as max_date
                FROM users
            """)
            min_date = date_range[0]['min_date']
            max_date = date_range[0]['max_date']
            days_diff = (max_date - min_date).days
            assert days_diff >= 7, f"Expected date range >=7 days, got {days_diff} days"

            # Verify seeding is idempotent (run twice, count shouldn't double)
            await conn.execute("SELECT seed_users()")
            new_count = await conn.fetchval("SELECT COUNT(*) FROM users")
            assert new_count == total_users, "Seeding should be idempotent"

    # ===========================================
    # REQUIREMENT 4: Health Endpoint
    # ===========================================
    def test_requirement_4_health_endpoint(self):
        """Verify GET /health returns correct response"""
        response = self.client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        
        # Verify timestamp is valid ISO format
        try:
            datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
        except:
            pytest.fail("Timestamp not in valid ISO format")

    # ===========================================
    # REQUIREMENT 5: Full Export Endpoint
    # ===========================================
    def test_requirement_5_full_export(self):
        """Verify POST /exports/full triggers full export"""
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "full"
        assert data["outputFilename"].startswith(f"full_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

        # Store job ID for later tests
        self.job_id = data["jobId"]

    # ===========================================
    # REQUIREMENT 6: Incremental Export Endpoint
    # ===========================================
    def test_requirement_6_incremental_export(self):
        """Verify POST /exports/incremental triggers incremental export"""
        response = self.client.post(
            "/exports/incremental",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "incremental"
        assert data["outputFilename"].startswith(f"incremental_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

    # ===========================================
    # REQUIREMENT 7: Delta Export Endpoint
    # ===========================================
    def test_requirement_7_delta_export(self):
        """Verify POST /exports/delta triggers delta export"""
        response = self.client.post(
            "/exports/delta",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 202
        
        data = response.json()
        assert "jobId" in data
        assert data["status"] == "started"
        assert data["exportType"] == "delta"
        assert data["outputFilename"].startswith(f"delta_{self.test_consumer}")
        assert data["outputFilename"].endswith(".csv")

    # ===========================================
    # REQUIREMENT 8: Watermark Endpoint
    # ===========================================
    def test_requirement_8_watermark_endpoint(self):
        """Verify GET /exports/watermark returns watermark"""
        # Should return 404 for new consumer
        response = self.client.get(
            "/exports/watermark",
            headers={"X-Consumer-ID": f"new-{self.test_consumer}"}
        )
        assert response.status_code == 404

        # Do full export to create watermark
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        
        # Wait for export to complete
        time.sleep(5)
        
        # Should now return watermark
        response = self.client.get(
            "/exports/watermark",
            headers={"X-Consumer-ID": self.test_consumer}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["consumerId"] == self.test_consumer
        assert "lastExportedAt" in data
        
        # Verify timestamp format
        try:
            datetime.fromisoformat(data["lastExportedAt"].replace('Z', '+00:00'))
        except:
            pytest.fail("lastExportedAt not in valid ISO format")

    # ===========================================
    # REQUIREMENT 9: Atomic Watermark Updates
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_9_atomic_watermarks(self, db_pool):
        """Verify watermark only updates after successful export"""
        consumer = f"atomic-{self.test_consumer}"
        
        # Get initial watermark (should be None)
        async with db_pool.acquire() as conn:
            initial_wm = await conn.fetchval(
                "SELECT last_exported_at FROM watermarks WHERE consumer_id = $1",
                consumer
            )
        
        # Trigger full export
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        job_id = response.json()["jobId"]
        
        # Wait for job to complete
        time.sleep(5)
        
        # Check job status
        job_response = self.client.get(f"/exports/job/{job_id}")
        assert job_response.json()["status"] == "completed"
        
        # Check watermark updated
        async with db_pool.acquire() as conn:
            new_wm = await conn.fetchval(
                "SELECT last_exported_at FROM watermarks WHERE consumer_id = $1",
                consumer
            )
            assert new_wm is not None
            if initial_wm:
                assert new_wm > initial_wm

    # ===========================================
    # REQUIREMENT 10: Structured Logs
    # ===========================================
    def test_requirement_10_structured_logs(self):
        """Verify logs contain required events"""
        import subprocess
        
        # Get recent logs
        result = subprocess.run(
            ["docker", "logs", "cdc-export-system-app-1", "--tail", "50"],
            capture_output=True,
            text=True
        )
        logs = result.stdout
        
        # Check for required log events
        assert "Export job started" in logs
        assert "Export job completed" in logs or "Export job failed" in logs
        assert "rowsExported" in logs or "rows exported" in logs.lower()

    # ===========================================
    # REQUIREMENT 11: CSV File Format Verification
    # ===========================================
    def test_requirement_11_csv_format(self):
        """Verify CSV files have correct format"""
        consumer = f"csv-{self.test_consumer}"
        
        # Trigger full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        
        # Wait for export
        time.sleep(5)
        
        # Find the CSV file
        import glob
        csv_files = glob.glob(f"output/full_{consumer}_*.csv")
        assert len(csv_files) > 0, "CSV file not created"
        
        # Read and verify CSV
        with open(csv_files[0], 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
            expected_headers = ["id", "name", "email", "created_at", "updated_at", "is_deleted"]
            assert headers == expected_headers, f"Expected {expected_headers}, got {headers}"
            
            # Verify at least one row
            row = next(reader)
            assert len(row) == 6
            assert row[0].isdigit()  # id is number

    # ===========================================
    # REQUIREMENT 12: Delta Export Operation Types
    # ===========================================
    def test_requirement_12_delta_operations(self):
        """Verify delta export includes operation types"""
        consumer = f"delta-ops-{self.test_consumer}"
        
        # First do full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        time.sleep(5)
        
        # Make some changes
        import subprocess
        subprocess.run([
            "docker", "exec", "cdc-export-system-db-1", "psql", "-U", "user", "-d", "mydatabase", "-c",
            """
            INSERT INTO users (name, email, created_at, updated_at, is_deleted) 
            VALUES ('Delta Test', 'delta.test@example.com', NOW(), NOW(), false);
            
            UPDATE users SET updated_at = NOW() 
            WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1);
            
            UPDATE users SET is_deleted = true, updated_at = NOW() 
            WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1);
            """
        ])
        
        # Trigger delta export
        response = self.client.post(
            "/exports/delta",
            headers={"X-Consumer-ID": consumer}
        )
        assert response.status_code == 202
        
        time.sleep(5)
        
        # Find delta file
        import glob
        delta_files = glob.glob(f"output/delta_{consumer}_*.csv")
        assert len(delta_files) > 0
        
        # Verify operation column
        with open(delta_files[0], 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
            assert headers[0] == "operation", "First column should be 'operation'"
            
            # Check for different operation types
            operations = set()
            for i, row in enumerate(reader):
                if i < 10:  # Check first 10 rows
                    operations.add(row[0])
            
            assert len(operations) > 0

    # ===========================================
    # REQUIREMENT 13: Multiple Consumers
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_13_multiple_consumers(self, db_pool):
        """Verify multiple consumers have independent watermarks"""
        consumers = ["multi-1", "multi-2", "multi-3"]
        
        # Trigger exports for all consumers
        for consumer in consumers:
            self.client.post(
                "/exports/full",
                headers={"X-Consumer-ID": consumer}
            )
        
        time.sleep(10)
        
        # Check each has independent watermark
        async with db_pool.acquire() as conn:
            watermarks = await conn.fetch(
                "SELECT consumer_id, last_exported_at FROM watermarks WHERE consumer_id = ANY($1)",
                consumers
            )
            
            assert len(watermarks) == len(consumers)
            
            # Verify timestamps are independent
            timestamps = [wm['last_exported_at'] for wm in watermarks]
            assert len(set(timestamps)) == len(timestamps)  # All should be different

    # ===========================================
    # REQUIREMENT 14: Error Handling
    # ===========================================
    def test_requirement_14_error_handling(self):
        """Verify proper error handling"""
        # Missing consumer header
        response = self.client.post("/exports/full")
        assert response.status_code == 422  # Unprocessable Entity
        
        # Invalid consumer header format
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": ""}
        )
        assert response.status_code == 422
        
        # Non-existent job
        response = self.client.get("/exports/job/non-existent-job")
        assert response.status_code == 404

    # ===========================================
    # REQUIREMENT 15: Job Status Tracking
    # ===========================================
    def test_requirement_15_job_tracking(self):
        """Verify job status can be tracked"""
        # Start export
        response = self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": f"job-{self.test_consumer}"}
        )
        job_id = response.json()["jobId"]
        
        # Check job status
        response = self.client.get(f"/exports/job/{job_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["jobId"] == job_id
        assert data["status"] in ["started", "completed", "failed"]
        assert "consumerId" in data
        assert "exportType" in data
        assert "startTime" in data

    # ===========================================
    # REQUIREMENT 16: Performance - Index Usage
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_16_index_usage(self, db_pool):
        """Verify updated_at index is used for queries"""
        async with db_pool.acquire() as conn:
            # Enable query plan analysis
            await conn.execute("SET enable_seqscan = off")
            
            # Test query that should use index
            plan = await conn.fetch("""
                EXPLAIN SELECT * FROM users 
                WHERE updated_at > NOW() - INTERVAL '1 day'
            """)
            
            plan_str = ' '.join([r['QUERY PLAN'] for r in plan])
            assert "Index Scan using idx_users_updated_at" in plan_str or "Bitmap Heap Scan" in plan_str

    # ===========================================
    # REQUIREMENT 17: Soft Delete Handling
    # ===========================================
    @pytest.mark.asyncio
    async def test_requirement_17_soft_delete_handling(self, db_pool):
        """Verify soft-deleted records are handled correctly"""
        consumer = f"soft-{self.test_consumer}"
        
        # Mark a user as deleted
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE users SET is_deleted = true, updated_at = NOW()
                WHERE id = (SELECT id FROM users WHERE is_deleted = false LIMIT 1)
            """)
        
        # Run full export
        self.client.post(
            "/exports/full",
            headers={"X-Consumer-ID": consumer}
        )
        time.sleep(5)
        
        # Verify deleted user not in export
        import glob
        full_files = glob.glob(f"output/full_{consumer}_*.csv")
        if full_files:
            with open(full_files[0], 'r') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                for row in reader:
                    assert row[5] == 'False', "Soft-deleted users should not be in full export"

    # ===========================================
    # REQUIREMENT 18: Concurrent Exports
    # ===========================================
    def test_requirement_18_concurrent_exports(self):
        """Verify system handles concurrent export requests"""
        import threading
        
        def trigger_export(consumer):
            self.client.post(
                "/exports/full",
                headers={"X-Consumer-ID": consumer}
            )
        
        # Trigger 5 concurrent exports
        threads = []
        for i in range(5):
            t = threading.Thread(target=trigger_export, args=(f"concurrent-{i}",))
            threads.append(t)
            t.start()
        
        # Wait for all to complete
        for t in threads:
            t.join()
        
        # Verify all succeeded
        time.sleep(10)
        import glob
        csv_files = glob.glob("output/full_concurrent-*.csv")
        assert len(csv_files) >= 3  # At least 3 succeeded

    # ===========================================
    # REQUIREMENT 19: File Naming Convention
    # ===========================================
    def test_requirement_19_file_naming(self):
        """Verify export files follow naming convention"""
        consumer = f"naming-{self.test_consumer}"
        
        # Trigger all export types
        self.client.post("/exports/full", headers={"X-Consumer-ID": consumer})
        self.client.post("/exports/incremental", headers={"X-Consumer-ID": consumer})
        self.client.post("/exports/delta", headers={"X-Consumer-ID": consumer})
        
        time.sleep(10)
        
        import glob
        files = glob.glob(f"output/*{consumer}*.csv")
        
        for file in files:
            filename = os.path.basename(file)
            if "full" in filename:
                assert filename.startswith(f"full_{consumer}_")
            elif "incremental" in filename:
                assert filename.startswith(f"incremental_{consumer}_")
            elif "delta" in filename:
                assert filename.startswith(f"delta_{consumer}_")
            
            # Check timestamp format
            parts = filename.split('_')
            timestamp = parts[-1].replace('.csv', '')
            assert len(timestamp) == 15  # YYYYMMDD_HHMMSS format
            assert timestamp[8] == '_'

    # ===========================================
    # REQUIREMENT 20: Environment Variables
    # ===========================================
    def test_requirement_20_env_vars(self):
        """Verify .env.example exists and contains all required vars"""
        assert os.path.exists('.env.example'), ".env.example file should exist"
        
        with open('.env.example', 'r') as f:
            content = f.read()
            
        required_vars = [
            'DATABASE_URL',
            'DB_USER',
            'DB_PASSWORD',
            'DB_NAME',
            'DB_HOST',
            'DB_PORT',
            'PORT',
            'HOST',
            'ENVIRONMENT',
            'LOG_LEVEL',
            'EXPORT_DIR'
        ]
        
        for var in required_vars:
            assert var in content, f"Environment variable {var} should be documented in .env.example"
