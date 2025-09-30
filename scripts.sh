ls -la ~/.prefect/storage/
cat ~/.prefect/storage/*

rm -rf ~/.prefect/storage/*

# Test in-memory caching
python3 annotations/caching/test_in_memory.py
python3 annotations/caching/test_customer_cache.py