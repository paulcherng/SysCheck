# VM Health Checker - 快速開始指南

## 前置需求

- Python 3.8 或更高版本
- pip (Python套件管理器)

## 安裝步驟

### 1. 安裝依賴套件

```bash
pip install -r requirements.txt
```

### 2. 準備配置文件

配置文件已經包含在 `config/default_config.yaml` 中,包含所有檢查項目的預設閾值。

### 3. 準備VM清單文件

**📖 完整的inventory配置說明請參考: [INVENTORY_GUIDE.md](INVENTORY_GUIDE.md)**

**🔍 快速參考: [INVENTORY_QUICK_REFERENCE.md](INVENTORY_QUICK_REFERENCE.md)**

根據你的需求選擇格式:

#### JSON格式 (推薦)
參考 `inventory_example.json` 創建你的清單文件:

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
    "sudo_password": "sudo_password"
  }
]
```

#### CSV格式
參考 `inventory_example.csv` 創建你的清單文件。

## 使用方式

### 遠程模式 (檢查多台VM)

```bash
python main.py --mode remote --inventory your_inventory.json --output ./output
```

### 本地模式 (檢查當前機器)

```bash
python main.py --mode local --output ./output
```

### 啟用自動修復

```bash
python main.py --mode remote --inventory your_inventory.json --remediation --output ./output
```

### 指定輸出格式

```bash
# 只輸出JSON (默認)
python main.py --mode remote --inventory your_inventory.json --format json

# 輸出JSON和CSV
python main.py --mode remote --inventory your_inventory.json --format json csv

# 輸出所有格式
python main.py --mode remote --inventory your_inventory.json --format json csv excel
```

## 查看報告

報告將保存在 `output/` 目錄中,文件名格式為 `results_YYYYMMDD_HHMMSS.json`

### JSON報告結構

```json
{
  "summary": {
    "total_vms": 1,
    "generated_at": "2025-11-20T11:00:00",
    "check_summary": {
      "cpu_usage": {
        "normal_count": 1,
        "abnormal_count": 0,
        "not_applicable_count": 0
      }
    }
  },
  "results": [
    {
      "vm_id": "vm-001",
      "display_name": "Production Web Server",
      "hostname": "web-server-01",
      "os_type": "linux",
      "checks": {
        "cpu_usage": {
          "status": "NORMAL",
          "message": "CPU usage is 15.5%",
          "details": {...}
        }
      }
    }
  ]
}
```

## 檢查項目說明

| 檢查項目 | 說明 | 支援平台 |
|---------|------|---------|
| CPU使用率 | 檢查CPU使用率是否超過閾值 | Windows, Linux |
| 記憶體使用率 | 檢查記憶體使用率是否超過閾值 | Windows, Linux |
| 磁碟使用率 | 檢查所有磁碟分區使用率 | Windows, Linux |
| NTP配置 | 驗證NTP伺服器配置 | Windows, Linux |
| 防毒軟體 | 檢查防毒軟體狀態和更新 | Windows, Linux |
| 日誌保留 | 驗證日誌保留策略 | Windows, Linux |
| 安全更新 | 檢查系統安全更新狀態 | Windows, Linux |
| 密碼策略 | 驗證密碼複雜度和過期策略 | Windows, Linux |
| 帳號管理 | 檢查特權帳號和共享帳號 | Windows, Linux |
| 網域加入 | 驗證機器是否加入指定網域 | Windows, Linux |

## 常見問題

### Q: 如何處理SSH金鑰認證?

A: 在inventory中設置:
```json
{
  "auth_method": "key",
  "password_or_key": "/path/to/private_key.pem"
}
```

### Q: 如何為Linux VM提供sudo密碼?

A: 在inventory中添加 `sudo_password` 欄位:
```json
{
  "sudo_password": "your_sudo_password"
}
```

### Q: 支援哪些連接方式?

A: 
- **On-Premises**: SSH (Linux), WinRM (Windows)
- **Azure**: SSH直連或Azure SDK
- **AWS**: SSH通過Session Manager或直連

### Q: 如何自定義檢查閾值?

A: 編輯 `config/default_config.yaml` 文件,修改對應的閾值設定。

### Q: 報告中的狀態代碼含義?

A:
- **NORMAL**: 檢查通過
- **ABNORMAL**: 檢查失敗,需要關注
- **NOT_APPLICABLE**: 檢查不適用(如:未安裝防毒軟體)

## 進階使用

### 自定義配置文件

```bash
python main.py --mode remote --inventory inventory.json --config custom_config.yaml
```

### 調整日誌級別

```bash
python main.py --mode remote --inventory inventory.json --log-level DEBUG
```

### 並發檢查多台VM

程式會自動並發檢查多台VM(最多10個並發),無需額外配置。

## 安全建議

1. **保護清單文件**: inventory文件包含敏感信息,請妥善保管
2. **使用SSH金鑰**: 優先使用SSH金鑰而非密碼認證
3. **限制權限**: 確保執行帳號只有必要的權限
4. **定期更新**: 定期更新工具和依賴套件

## 技術支援

如有問題,請參考:
- 專案結構說明: `PROJECT_STRUCTURE.md`
- 詳細設計文檔: `.kiro/specs/vm-health-checker/design.md`
- 需求文檔: `.kiro/specs/vm-health-checker/requirements.md`
