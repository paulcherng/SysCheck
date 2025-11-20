# VM Health Checker - 部署指南

## 概述

VM Health Checker 可以打包成獨立的可執行文件,無需在目標系統上安裝Python或其他依賴。本文檔說明如何構建和部署該工具。

## 構建可執行文件

### 前置需求

- Python 3.8 或更高版本
- 已安裝所有依賴套件:
  ```bash
  pip install -r requirements.txt
  pip install pyinstaller
  ```

### Windows 構建

1. 打開命令提示符或PowerShell
2. 切換到專案根目錄
3. 執行構建腳本:
   ```cmd
   build_windows.bat
   ```
4. 構建完成後,可執行文件將位於: `vmhealthcheck.exe`

### Linux 構建

1. 打開終端
2. 切換到專案根目錄
3. 賦予構建腳本執行權限:
   ```bash
   chmod +x build_linux.sh
   ```
4. 執行構建腳本:
   ```bash
   ./build_linux.sh
   ```
5. 構建完成後,可執行文件將位於: `vmhealthcheck`

### 構建輸出

構建過程會生成以下文件和目錄:
- `build/` - 構建臨時文件(可刪除)
- `dist/` - 包含最終可執行文件的目錄
- `vmhealthcheck.exe` (Windows) 或 `vmhealthcheck` (Linux) - 最終可執行文件

## 部署

### 文件準備

部署時需要準備以下文件:

1. **可執行文件**:
   - Windows: `vmhealthcheck.exe`
   - Linux: `vmhealthcheck`

2. **配置文件** (可選):
   - `config/default_config.yaml` - 如果需要自定義配置

3. **VM清單文件**:
   - 創建包含目標VM信息的JSON或CSV文件
   - 參考 `inventory_example.json` 或 `inventory_example.csv`

### 遠程模式部署

遠程模式適用於從控制機器檢查多台VM。

#### 部署步驟

1. 將可執行文件複製到控制機器
2. 創建VM清單文件(inventory.json或inventory.csv)
3. (可選)自定義配置文件
4. 執行健康檢查:

**Windows**:
```cmd
vmhealthcheck.exe --mode remote --inventory inventory.json --output ./output
```

**Linux**:
```bash
./vmhealthcheck --mode remote --inventory inventory.json --output ./output
```

#### 清單文件範例

**JSON格式** (推薦):
```json
[
  {
    "vm_id": "vm-001",
    "display_name": "Production Web Server",
    "os_type": "linux",
    "os_distro": "ubuntu",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.100",
    "port": 22,
    "auth_method": "password",
    "username": "admin",
    "password_or_key": "your_password",
    "ntp_policy_group": "default",
    "av_product": "ClamAV",
    "log_policy_group": "default",
    "sudo_password": "sudo_password_if_needed"
  }
]
```

**CSV格式**:
```csv
vm_id,display_name,os_type,os_distro,env_type,host_or_ip,port,auth_method,username,password_or_key,ntp_policy_group,av_product,log_policy_group,sudo_password
vm-001,Production Web Server,linux,ubuntu,onprem,192.168.1.100,22,password,admin,your_password,default,ClamAV,default,sudo_password_if_needed
```

### 本地模式部署

本地模式適用於在隔離的VM上直接執行檢查。

#### 部署步驟

1. 將可執行文件複製到目標VM
2. (可選)自定義配置文件
3. 在目標VM上執行:

**Windows**:
```cmd
vmhealthcheck.exe --mode local --output ./output
```

**Linux**:
```bash
./vmhealthcheck --mode local --output ./output
```

4. 收集輸出目錄中的報告文件

#### 自動化部署

可以通過腳本自動部署到多台VM:

**Windows PowerShell範例**:
```powershell
$vms = @("vm1", "vm2", "vm3")
foreach ($vm in $vms) {
    Copy-Item vmhealthcheck.exe \\$vm\c$\temp\
    Invoke-Command -ComputerName $vm -ScriptBlock {
        cd C:\temp
        .\vmhealthcheck.exe --mode local --output ./output
    }
    Copy-Item \\$vm\c$\temp\output\* .\collected_reports\$vm\
}
```

**Linux Bash範例**:
```bash
#!/bin/bash
VMS=("vm1" "vm2" "vm3")
for vm in "${VMS[@]}"; do
    scp vmhealthcheck user@$vm:/tmp/
    ssh user@$vm "cd /tmp && ./vmhealthcheck --mode local --output ./output"
    scp -r user@$vm:/tmp/output/* ./collected_reports/$vm/
done
```

## 命令列選項

### 基本選項

- `--mode {remote|local}` - 執行模式(必需)
- `--inventory FILE` - VM清單文件路徑(remote模式必需)
- `--config FILE` - 配置文件路徑(默認: config/default_config.yaml)
- `--output DIR` - 輸出目錄(默認: ./output)

### 輸出格式

- `--format {json,csv,excel}` - 輸出格式(默認: json)
  - 可指定多個格式: `--format json csv excel`

### 修復選項

- `--remediation` - 啟用交互式修復功能

### 日誌選項

- `--log-level {DEBUG,INFO,WARNING,ERROR}` - 日誌級別(默認: INFO)

### 使用範例

```bash
# 遠程模式,只輸出JSON
./vmhealthcheck --mode remote --inventory vms.json --output ./reports

# 遠程模式,輸出JSON和CSV
./vmhealthcheck --mode remote --inventory vms.json --format json csv

# 遠程模式,啟用修復
./vmhealthcheck --mode remote --inventory vms.json --remediation

# 本地模式
./vmhealthcheck --mode local --output ./reports

# 本地模式,詳細日誌
./vmhealthcheck --mode local --log-level DEBUG
```

## 輸出報告

### 報告位置

報告將保存在指定的輸出目錄中,文件名格式為:
- JSON: `results_YYYYMMDD_HHMMSS.json`
- CSV: `results_YYYYMMDD_HHMMSS.csv`
- Excel: `results_YYYYMMDD_HHMMSS.xlsx`

### 報告內容

每個報告包含:
1. **摘要信息**:
   - 檢查的VM總數
   - 生成時間
   - 各檢查項目的統計(正常/異常/不適用)

2. **詳細結果**:
   - VM基本信息(ID、名稱、hostname、OS類型等)
   - 各檢查項目的狀態和詳細信息
   - 異常項目的具體描述

## 配置文件

### 默認配置

工具內置默認配置,可以通過配置文件覆蓋。

### 自定義配置

創建 `custom_config.yaml`:

```yaml
thresholds:
  cpu_usage_percent: 90  # CPU使用率閾值
  memory_usage_percent: 90  # 記憶體使用率閾值
  disk_usage_percent: 90  # 磁碟使用率閾值
  av_definition_age_days: 3  # 防毒定義更新天數
  av_scan_age_days: 30  # 防毒掃描天數
  security_update_age_days: 60  # 安全更新天數
  log_retention_days: 180  # 日誌保留天數

ntp:
  approved_servers:
    - "NTP.iead.local"
    - "IEDC*.iead.local"
    - "watch.stdtime.gov.tw"

password_policy:
  privileged:
    min_length: 12
    max_age_days: 90
    complexity_classes: 3
  high_privilege:
    min_length: 8
    max_age_days: 90
    complexity_classes: 3

timeouts:
  connection_timeout: 30
  command_timeout: 60
  vm_check_timeout: 600
```

使用自定義配置:
```bash
./vmhealthcheck --mode remote --inventory vms.json --config custom_config.yaml
```

## 安全考慮

### 清單文件保護

清單文件包含敏感信息(密碼、SSH金鑰),必須妥善保護:

1. **文件權限**:
   - Linux: `chmod 600 inventory.json`
   - Windows: 使用NTFS權限限制訪問

2. **版本控制**:
   - 不要將清單文件提交到版本控制系統
   - 使用 `.gitignore` 排除清單文件

3. **加密**:
   - 考慮對清單文件進行加密存儲
   - 使用密鑰管理系統存儲憑證

### SSH金鑰認證

優先使用SSH金鑰而非密碼:

```json
{
  "auth_method": "key",
  "password_or_key": "/path/to/private_key.pem"
}
```

### Sudo密碼

Linux VM的sudo密碼:
- 僅在必要時提供
- 確保清單文件受到保護
- 定期輪換密碼

## 故障排除

### 連接失敗

**問題**: 無法連接到VM

**解決方案**:
1. 檢查網絡連接
2. 驗證IP地址和端口
3. 確認防火牆規則
4. 檢查SSH/WinRM服務狀態
5. 驗證憑證正確性

### 權限錯誤

**問題**: 命令執行失敗,權限不足

**解決方案**:
1. Linux: 提供sudo_password
2. Windows: 使用管理員帳號
3. 檢查帳號權限設置

### 檢查超時

**問題**: 檢查執行超時

**解決方案**:
1. 增加配置文件中的超時設置
2. 檢查VM性能和負載
3. 檢查網絡延遲

### 報告生成失敗

**問題**: 無法生成報告

**解決方案**:
1. 檢查輸出目錄權限
2. 確保磁碟空間充足
3. 檢查日誌文件中的錯誤信息

## 性能優化

### 並發檢查

工具自動並發檢查多台VM(最多10個並發),無需額外配置。

### 減少檢查時間

1. 使用SSH金鑰認證(比密碼快)
2. 優化網絡連接
3. 調整超時設置
4. 只檢查必要的VM

## 維護

### 定期任務

1. **更新工具**: 定期重新構建以獲取最新功能和修復
2. **輪換憑證**: 定期更新清單文件中的密碼和金鑰
3. **審查配置**: 定期檢查配置文件是否符合最新政策
4. **清理報告**: 定期清理舊的報告文件

### 日誌管理

工具會生成日誌文件,建議:
1. 定期審查日誌以發現問題
2. 設置日誌輪換以控制磁碟使用
3. 保留日誌以供審計

## 支援

如有問題,請參考:
- 快速開始指南: `QUICKSTART.md`
- 專案結構: `PROJECT_STRUCTURE.md`
- 主要文檔: `README.md`
- 設計文檔: `.kiro/specs/vm-health-checker/design.md`
