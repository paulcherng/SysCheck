# VM Health Checker - 測試指南

## 概述

本目錄包含VM Health Checker的單元測試、集成測試和系統測試。

## 測試結構

```
tests/
├── __init__.py                 # 測試包初始化
├── README.md                   # 本文件
├── test_config.py              # 配置加載測試
├── test_inventory.py           # 清單加載測試
├── test_checks.py              # 檢查模組測試(待實現)
├── test_connection.py          # 連接適配器測試(待實現)
├── test_osprobe.py             # OS探測測試(待實現)
└── integration/                # 集成測試(待實現)
    └── test_end_to_end.py
```

## 運行測試

### 安裝測試依賴

```bash
pip install -r requirements-dev.txt
```

### 運行所有測試

```bash
pytest
```

### 運行特定測試文件

```bash
pytest tests/test_config.py
pytest tests/test_inventory.py
```

### 運行特定測試函數

```bash
pytest tests/test_config.py::test_load_valid_config
```

### 顯示詳細輸出

```bash
pytest -v
```

### 顯示測試覆蓋率

```bash
pytest --cov=vmhealthcheck --cov-report=html
```

覆蓋率報告將生成在 `htmlcov/index.html`

### 運行特定標記的測試

```bash
# 只運行單元測試
pytest -m unit

# 只運行集成測試
pytest -m integration

# 跳過慢速測試
pytest -m "not slow"
```

## 測試類型

### 單元測試

測試單個組件的功能,使用mock對象隔離依賴。

**已實現**:
- `test_config.py` - 配置加載和驗證
- `test_inventory.py` - 清單加載和驗證

**待實現**:
- `test_checks.py` - 各檢查模組的邏輯
- `test_connection.py` - 連接適配器
- `test_osprobe.py` - OS探測器
- `test_reporter.py` - 報告生成器

### 集成測試

測試多個組件協同工作的情況。

**待實現**:
- 端到端檢查流程
- 連接到測試VM並執行檢查
- 報告生成和格式驗證

### 系統測試

在真實環境中測試完整系統。

**待實現**:
- 在Docker容器中測試
- 在真實VM上測試
- 測試所有支援的OS和環境

## 編寫測試

### 測試命名規範

- 測試文件: `test_<module_name>.py`
- 測試類: `Test<ClassName>`
- 測試函數: `test_<what_is_being_tested>`

### 測試結構

```python
def test_feature_name():
    """Test description"""
    # Arrange - 準備測試數據和環境
    test_data = create_test_data()
    
    # Act - 執行被測試的功能
    result = function_under_test(test_data)
    
    # Assert - 驗證結果
    assert result == expected_value
```

### 使用Fixtures

```python
import pytest

@pytest.fixture
def sample_config():
    """Provide a sample configuration for tests"""
    return Config(
        thresholds=ThresholdConfig(
            cpu_usage_percent=90,
            memory_usage_percent=90
        )
    )

def test_with_fixture(sample_config):
    """Test using a fixture"""
    assert sample_config.thresholds.cpu_usage_percent == 90
```

### 使用Mock

```python
from unittest.mock import Mock, patch

def test_with_mock():
    """Test using mock objects"""
    mock_connection = Mock()
    mock_connection.execute_command.return_value = CommandResult(
        stdout="output",
        stderr="",
        exit_code=0
    )
    
    # Test code using mock_connection
    result = some_function(mock_connection)
    
    # Verify mock was called correctly
    mock_connection.execute_command.assert_called_once()
```

### 測試異常處理

```python
import pytest

def test_exception_handling():
    """Test that exceptions are handled correctly"""
    with pytest.raises(ValueError):
        function_that_should_raise_error()
```

## 測試最佳實踐

1. **獨立性**: 每個測試應該獨立運行,不依賴其他測試
2. **可重複性**: 測試應該每次運行都產生相同的結果
3. **快速**: 單元測試應該快速執行(< 1秒)
4. **清晰**: 測試名稱和斷言應該清楚表達測試意圖
5. **完整**: 測試應該覆蓋正常情況、邊界情況和錯誤情況

## 持續集成

測試應該在以下情況自動運行:
- 每次代碼提交
- 每次Pull Request
- 每次發布前

## 測試數據

測試使用的敏感數據(密碼、金鑰)應該:
- 使用假數據或mock對象
- 不要提交真實憑證到版本控制
- 使用環境變量或配置文件(不提交到版本控制)

## 故障排除

### 測試失敗

1. 查看詳細錯誤信息: `pytest -v`
2. 查看完整輸出: `pytest -s`
3. 只運行失敗的測試: `pytest --lf`
4. 進入調試模式: `pytest --pdb`

### 導入錯誤

確保已安裝所有依賴:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 權限錯誤

某些測試可能需要特定權限(如創建臨時文件)。確保測試運行在有適當權限的環境中。

## 貢獻

添加新功能時,請同時添加相應的測試:
1. 為新模組創建測試文件
2. 測試正常情況和錯誤情況
3. 確保測試覆蓋率不降低
4. 運行所有測試確保沒有破壞現有功能
