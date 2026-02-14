"""
Main entry point for refactored Kafka→MinIO pipeline

This is a refactored version following best practices:
- Configuration externalized to .env
- Modular architecture (separate classes)
- DRY principle applied
- Proper error handling
- Type hints
"""

from src.pipeline.orchestrator import PipelineOrchestrator


if __name__ == "__main__":
    pipeline = PipelineOrchestrator()
    pipeline.run()
