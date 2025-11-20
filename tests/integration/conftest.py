"""
Pytest configuration for integration tests
"""
import pytest


def pytest_addoption(parser):
    """Add custom command line options"""
    parser.addoption(
        "--docker",
        action="store_true",
        default=False,
        help="Run tests that require Docker containers"
    )


def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "docker: mark test as requiring Docker containers"
    )
    config.addinivalue_line(
        "markers", "requires_vm: mark test as requiring real VM environment"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection based on command line options"""
    if not config.getoption("--docker"):
        skip_docker = pytest.mark.skip(reason="need --docker option to run")
        for item in items:
            if "docker" in item.keywords:
                item.add_marker(skip_docker)
