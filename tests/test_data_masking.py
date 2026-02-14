"""
Test Suite for Data Masking Module
===================================
Tests LGPD compliance and data anonymization

Run:
    pytest tests/test_data_masking.py -v
    pytest tests/test_data_masking.py --cov=src.data_masking
"""

import pytest
import pandas as pd
from src.security.masking.masker import DataMasker, DataAnonymizer


class TestDataMasker:
    """Test cases for DataMasker class"""
    
    @pytest.fixture
    def masker(self):
        """Create DataMasker instance with test salt"""
        return DataMasker(salt="test-salt-2026")
    
    def test_mask_cpf_formatted(self, masker):
        """Test CPF masking with formatting"""
        cpf = "123.456.789-01"
        masked = masker.mask_cpf(cpf)
        
        assert masked == "123.***.**-01"
        assert "456" not in masked
        assert "789" not in masked
    
    def test_mask_cpf_unformatted(self, masker):
        """Test CPF masking without formatting"""
        cpf = "12345678901"
        masked = masker.mask_cpf(cpf)
        
        assert masked == "123***01"
        assert "456" not in masked
    
    def test_mask_cpf_invalid(self, masker):
        """Test CPF masking with invalid input"""
        assert masker.mask_cpf("123") == "INVALID_CPF"
        assert masker.mask_cpf("") == ""
        assert masker.mask_cpf(None) == ""
    
    def test_mask_investor_id(self, masker):
        """Test investor ID masking"""
        investor_id = "INV123456789"
        masked = masker.mask_investor_id(investor_id)
        
        assert masked == "INV***789"
        assert "123456" not in masked
    
    def test_mask_investor_id_short(self, masker):
        """Test investor ID masking with short input"""
        assert masker.mask_investor_id("ABC") == "***"
        assert masker.mask_investor_id("") == "***"
    
    def test_hash_sensitive(self, masker):
        """Test irreversible hashing"""
        data = "user@email.com"
        hashed = masker.hash_sensitive(data)
        
        # Hash should be 64 chars (SHA-256 hex)
        assert len(hashed) == 64
        
        # Same input = same hash
        assert masker.hash_sensitive(data) == hashed
        
        # Different input = different hash
        assert masker.hash_sensitive("other@email.com") != hashed
    
    def test_hash_sensitive_with_salt(self):
        """Test that different salts produce different hashes"""
        masker1 = DataMasker(salt="salt1")
        masker2 = DataMasker(salt="salt2")
        
        data = "sensitive_data"
        hash1 = masker1.hash_sensitive(data)
        hash2 = masker2.hash_sensitive(data)
        
        assert hash1 != hash2
    
    def test_anonymize_price(self, masker):
        """Test price bucketing"""
        # Test default bucket size (5.0)
        assert masker.anonymize_price(42.73) == "40.00-45.00"
        assert masker.anonymize_price(127.85) == "125.00-130.00"
        assert masker.anonymize_price(0.5) == "0.00-5.00"
        
        # Test custom bucket size
        assert masker.anonymize_price(42.73, bucket_size=10.0) == "40.00-50.00"
        
        # Test None
        assert masker.anonymize_price(None) == "N/A"
    
    def test_mask_volume(self, masker):
        """Test volume categorization"""
        assert masker.mask_volume(500) == "low"
        assert masker.mask_volume(5000) == "medium"
        assert masker.mask_volume(50000) == "high"
        assert masker.mask_volume(150000) == "very_high"
        assert masker.mask_volume(None) == "unknown"
    
    def test_mask_email(self, masker):
        """Test email masking"""
        assert masker.mask_email("user@example.com") == "u***@example.com"
        assert masker.mask_email("admin@santander.com.br") == "a***@santander.com.br"
        
        # Invalid emails
        assert masker.mask_email("notanemail") == "***@***.***"
        assert masker.mask_email("") == "***@***.***"
    
    def test_apply_masking_full(self, masker):
        """Test complete data masking"""
        data = {
            "cpf": "123.456.789-01",
            "investor_id": "INV123456789",
            "email": "investor@example.com",
            "price": 42.73,
            "volume": 15000,
            "sensitive_account": "ACC987654321"
        }
        
        masked = masker.apply_masking(data)
        
        # Check all fields are masked
        assert masked["cpf"] == "123.***.**-01"
        assert masked["investor_id"] == "INV***789"
        assert masked["email"] == "i***@example.com"
        assert masked["price_anonymized"] == "40.00-45.00"
        assert masked["volume_category"] == "high"
        assert len(masked["sensitive_account"]) == 64  # SHA-256 hash
        
        # Original data should not be modified
        assert data["cpf"] == "123.456.789-01"
    
    def test_apply_masking_partial(self, masker):
        """Test masking with missing fields"""
        data = {
            "ticker": "PETR4",
            "price": 30.5
        }
        
        masked = masker.apply_masking(data)
        
        assert masked["ticker"] == "PETR4"  # Not masked
        assert masked["price_anonymized"] == "30.00-35.00"
    
    def test_mask_dataframe(self, masker):
        """Test DataFrame masking"""
        df = pd.DataFrame({
            "cpf": ["123.456.789-01", "987.654.321-99"],
            "investor_id": ["INV111111111", "INV222222222"],
            "price": [42.73, 127.85],
            "volume": [5000, 150000]
        })
        
        columns_to_mask = {
            "cpf": "cpf",
            "investor_id": "investor_id",
            "price": "price",
            "volume": "volume"
        }
        
        df_masked = masker.mask_dataframe(df, columns_to_mask)
        
        # Check DataFrame structure
        assert len(df_masked) == 2
        assert "cpf" in df_masked.columns
        assert "price_anonymized" in df_masked.columns
        assert "volume_category" in df_masked.columns
        
        # Check values
        assert df_masked.iloc[0]["cpf"] == "123.***.**-01"
        assert df_masked.iloc[0]["investor_id"] == "INV***111"
        assert df_masked.iloc[0]["price_anonymized"] == "40.00-45.00"
        assert df_masked.iloc[0]["volume_category"] == "medium"
        
        # Original DataFrame should not be modified
        assert df.iloc[0]["cpf"] == "123.456.789-01"


class TestDataAnonymizer:
    """Test cases for DataAnonymizer class"""
    
    def test_k_anonymity(self):
        """Test k-anonymity implementation"""
        df = pd.DataFrame({
            "age": [25, 25, 25, 30, 30, 35],
            "zip": ["12345", "12345", "12345", "54321", "54321", "99999"],
            "salary": [50000, 52000, 51000, 60000, 61000, 70000]
        })
        
        # Apply 2-anonymity on age and zip
        df_anon = DataAnonymizer.k_anonymity(df, ["age", "zip"], k=2)
        
        # Should keep groups with >= 2 records
        assert len(df_anon) == 5  # Drops the single record (35, 99999)
        
        # Apply 3-anonymity
        df_anon3 = DataAnonymizer.k_anonymity(df, ["age", "zip"], k=3)
        assert len(df_anon3) == 3  # Only keeps (25, 12345) group
    
    def test_add_noise(self):
        """Test differential privacy noise addition"""
        df = pd.DataFrame({
            "price": [100.0, 200.0, 300.0],
            "volume": [1000, 2000, 3000]
        })
        
        df_noisy = DataAnonymizer.add_noise(df, ["price"], noise_percentage=0.05)
        
        # Values should be different but close
        assert df_noisy.iloc[0]["price"] != 100.0
        assert 90.0 < df_noisy.iloc[0]["price"] < 110.0  # ±10%
        
        # Volume should be unchanged
        assert df_noisy.iloc[0]["volume"] == 1000


class TestIntegration:
    """Integration tests for real-world scenarios"""
    
    def test_pipeline_data_masking(self):
        """Test masking in a typical pipeline scenario"""
        masker = DataMasker(salt="pipeline-salt")
        
        # Simulate streaming data
        raw_data = {
            "ticker": "PETR4",
            "timestamp": "2026-02-12T10:30:00",
            "price": 42.73,
            "volume": 15000,
            "investor_id": "INV123456789",
            "cpf": "123.456.789-01"
        }
        
        # Apply masking (Silver layer)
        masked = masker.apply_masking(raw_data)
        
        # Verify LGPD compliance
        assert "456" not in masked["cpf"]  # Middle digits masked
        assert "123456" not in masked["investor_id"]  # Partial masking
        assert "price_anonymized" in masked  # Price bucketed
        assert masked["volume_category"] == "high"  # Volume categorized
        
        # Original fields still present for internal use
        assert masked["ticker"] == "PETR4"
        assert masked["timestamp"] == "2026-02-12T10:30:00"
    
    def test_batch_dataframe_masking(self):
        """Test masking large DataFrame (batch processing)"""
        masker = DataMasker(salt="batch-salt")
        
        # Simulate batch data
        df = pd.DataFrame({
            "ticker": ["PETR4", "VALE3", "ITUB4"] * 100,
            "cpf": ["123.456.789-01"] * 300,
            "price": [42.73, 67.85, 24.50] * 100,
            "volume": [15000, 75000, 5000] * 100
        })
        
        # Apply masking
        df_masked = masker.mask_dataframe(df, {
            "cpf": "cpf",
            "price": "price",
            "volume": "volume"
        })
        
        # Verify all 300 records masked
        assert len(df_masked) == 300
        assert all(df_masked["cpf"] == "123.***.**-01")
        assert "price_anonymized" in df_masked.columns
        assert all(df_masked["volume_category"].isin(["low", "medium", "high", "very_high"]))


# Performance tests
class TestPerformance:
    """Performance tests for masking operations"""
    
    @pytest.mark.skipif(
        "benchmark" not in dir(pytest),
        reason="pytest-benchmark not installed"
    )
    def test_hash_performance(self, masker, benchmark):
        """Benchmark hashing performance"""
        try:
            def hash_data():
                return masker.hash_sensitive("sensitive_data@example.com")
            
            result = benchmark(hash_data)
            assert len(result) == 64
        except Exception as e:
            pytest.skip(f"Benchmark fixture not available: {e}")
    
    def test_dataframe_masking_performance(self, masker):
        """Test masking performance on large DataFrame"""
        import time
        
        # Create large dataset
        df = pd.DataFrame({
            "cpf": ["123.456.789-01"] * 10000,
            "price": [42.73] * 10000
        })
        
        start = time.time()
        df_masked = masker.mask_dataframe(df, {"cpf": "cpf", "price": "price"})
        duration = time.time() - start
        
        # Should complete in < 5 seconds
        assert duration < 5.0
        assert len(df_masked) == 10000


# Fixtures for benchmark (optional, requires pytest-benchmark)
@pytest.fixture
def masker():
    return DataMasker(salt="benchmark-salt")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=src.data_masking", "--cov-report=html"])
