# 系統測試指南

## 概述

系統測試在真實環境中驗證完整系統的功能,包括所有支援的操作系統和環境。

## 測試環境

### 必需的測試VM

1. **Windows Server 2022**
   - 加入域
   - 安裝Windows Defender
   - 配置NTP
   - 啟用WinRM

2. **Ubuntu 22.04 LTS**
   - 安裝ClamAV
   - 配置chrony
   - 配置SSH
   - 配置sudo

3. **CentOS 8 Stream**
   - 安裝防毒軟體
   - 配置chronyd
   - 配置SSH

4. **Rocky Linux 9**
   - 安裝防毒軟體
   - 配置chronyd
   - 配置SSH

### 環境類型

測試應覆蓋:
- On-Premises環境
- Azure環境
- AWS環境

## 測試計劃

### 1. 功能測試

#### 1.1 遠程模式

**測試步驟**:
1. 準備包含所有測試VM的清單文件
2. 執行健康檢查:
   ```bash
   ./vmhealthcheck --mode remote --inventory test_vms.json --output ./test_results
   ```
3. 驗證所有VM都被檢查
4. 驗證報告生成正確

**預期結果**:
- 所有VM成功連接
- 所有檢查項目執行
- 生成完整報告

#### 1.2 本地模式

**測試步驟**:
1. 在每台測試VM上執行:
   ```bash
   ./vmhealthcheck --mode local --output ./local_results
   ```
2. 驗證檢查結果
3. 收集報告文件

**預期結果**:
- 正確檢測本地OS
- 所有檢查項目執行
- 生成本地報告

### 2. 檢查項目測試

驗證每個檢查項目在所有支援的OS上正常工作:

#### 2.1 資源使用檢查
- CPU使用率
- 記憶體使用率
- 磁碟使用率

#### 2.2 合規性檢查
- NTP配置
- 防毒軟體
- 日誌保留
- 安全更新
- 密碼策略
- 帳號管理
- 網域加入

### 3. 輸出格式測試

測試所有輸出格式:

```bash
# JSON格式
./vmhealthcheck --mode remote --inventory test_vms.json --format json

# CSV格式
./vmhealthcheck --mode remote --inventory test_vms.json --format csv

# Excel格式
./vmhealthcheck --mode remote --inventory test_vms.json --format excel

# 多種格式
./vmhealthcheck --mode remote --inventory test_vms.json --format json csv excel
```

**驗證**:
- 所有格式生成成功
- 數據一致性
- 格式正確性

### 4. 修復功能測試

測試交互式修復:

```bash
./vmhealthcheck --mode remote --inventory test_vms.json --remediation
```

**測試場景**:
1. 防毒定義更新
2. 防毒全盤掃描
3. 安全更新安裝
4. 密碼策略修復指導

### 5. 錯誤處理測試

#### 5.1 連接失敗
- 測試無法連接的VM
- 驗證錯誤處理和日誌

#### 5.2 認證失敗
- 測試錯誤的憑證
- 驗證錯誤訊息

#### 5.3 超時處理
- 測試命令超時
- 驗證超時處理

#### 5.4 權限不足
- 測試權限不足的情況
- 驗證錯誤處理

### 6. 性能測試

#### 6.1 並發測試
- 測試同時檢查10台VM
- 測試同時檢查50台VM
- 測試同時檢查100台VM

#### 6.2 執行時間
- 記錄單台VM的檢查時間
- 記錄多台VM的總執行時間

### 7. 安全測試

#### 7.1 憑證保護
- 驗證密碼不出現在日誌中
- 驗證密碼不出現在報告中

#### 7.2 連接安全
- 驗證SSH加密連接
- 驗證WinRM HTTPS連接

## 測試檢查清單

### 準備階段
- [ ] 準備所有測試VM
- [ ] 配置網絡連接
- [ ] 準備測試清單文件
- [ ] 準備測試配置文件

### 執行階段
- [ ] 遠程模式功能測試
- [ ] 本地模式功能測試
- [ ] 所有檢查項目測試
- [ ] 輸出格式測試
- [ ] 修復功能測試
- [ ] 錯誤處理測試
- [ ] 性能測試
- [ ] 安全測試

### 驗證階段
- [ ] 檢查所有報告
- [ ] 驗證數據準確性
- [ ] 驗證錯誤處理
- [ ] 驗證性能指標
- [ ] 驗證安全性

## 測試報告

測試完成後,生成測試報告包含:

1. **測試環境信息**
   - VM配置
   - 網絡配置
   - 軟體版本

2. **測試結果**
   - 通過的測試
   - 失敗的測試
   - 跳過的測試

3. **問題記錄**
   - 發現的問題
   - 問題嚴重程度
   - 修復建議

4. **性能數據**
   - 執行時間
   - 資源使用
   - 並發性能

5. **建議**
   - 改進建議
   - 優化建議

## 測試自動化

### 自動化系統測試套件

系統測試已自動化,可通過以下方式運行:

```bash
# 使用Python運行系統測試
python tests/system/run_system_tests.py --inventory test_inventory.json --output test_results

# 運行特定測試套件
python tests/system/run_system_tests.py --inventory test_inventory.json --suite functional
python tests/system/run_system_tests.py --inventory test_inventory.json --suite performance

# 使用CI腳本
# Linux/Mac:
export TEST_INVENTORY_FILE=test_inventory.json
./tests/system/ci_system_tests.sh

# Windows:
set TEST_INVENTORY_FILE=test_inventory.json
tests\system\ci_system_tests.bat
```

### 可用的測試套件

1. **functional** - 功能測試 (遠程模式、本地模式、所有檢查模組)
2. **output_formats** - 輸出格式測試 (JSON、CSV、Excel)
3. **remediation** - 修復功能測試
4. **performance** - 性能測試 (並發10/50/100台VM)
5. **security** - 安全測試 (憑證保護)
6. **error_handling** - 錯誤處理測試

### CI/CD集成

建議使用CI/CD pipeline自動化系統測試:

```yaml
# .github/workflows/system-test.yml
name: System Tests

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  system-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.8'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run system tests
        env:
          TEST_INVENTORY_FILE: ${{ secrets.TEST_INVENTORY_FILE }}
        run: ./tests/system/ci_system_tests.sh
      - name: Upload test results
        uses: actions/upload-artifact@v2
        with:
          name: test-results
          path: test_results/
```

## 注意事項

1. 系統測試需要較長時間(可能數小時)
2. 需要真實的VM環境和網絡連接
3. 某些測試可能會修改VM狀態
4. 建議在隔離的測試環境中運行
5. 定期運行系統測試(如每週或每次發布前)
