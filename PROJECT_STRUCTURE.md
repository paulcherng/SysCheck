# VM Health Checker - 專案結構

## 目錄結構

```
SysCheck/
├── .kiro/                          # Kiro IDE 配置和規格文檔
│   └── specs/
│       └── vm-health-checker/      # 功能規格文檔
│           ├── requirements.md     # 需求文檔
│           ├── design.md          # 設計文檔
│           └── tasks.md           # 任務清單
│
├── config/                         # 配置文件目錄
│   └── default_config.yaml        # 默認配置文件
│
├── output/                         # 報告輸出目錄
│   └── .gitkeep                   # 保留空目錄
│
├── tests/                          # 單元測試目錄
│   └── __init__.py
│
├── vmhealthcheck/                  # 主程式包
│   ├── __init__.py
│   │
│   ├── checks/                    # 檢查模組
│   │   ├── __init__.py
│   │   ├── base.py               # 檢查基類
│   │   ├── cpu_check.py          # CPU使用率檢查
│   │   ├── memory_check.py       # 記憶體使用率檢查
│   │   ├── disk_check.py         # 磁碟使用率檢查
│   │   ├── ntp_check.py          # NTP配置檢查
│   │   ├── antivirus_check.py    # 防毒軟體檢查
│   │   ├── log_retention_check.py # 日誌保留檢查
│   │   ├── security_update_check.py # 安全更新檢查
│   │   ├── password_policy_check.py # 密碼策略檢查
│   │   ├── account_management_check.py # 帳號管理檢查
│   │   └── domain_join_check.py  # 網域加入檢查
│   │
│   ├── connection/                # 連接適配器
│   │   ├── __init__.py
│   │   ├── base.py               # 連接基類
│   │   ├── ssh_adapter.py        # SSH連接
│   │   ├── winrm_adapter.py      # WinRM連接
│   │   ├── local_adapter.py      # 本地連接
│   │   ├── azure_adapter.py      # Azure連接
│   │   └── aws_adapter.py        # AWS連接
│   │
│   ├── osprobe/                   # 作業系統探測
│   │   ├── __init__.py
│   │   ├── base.py               # 探測基類
│   │   ├── linux_probe.py        # Linux探測
│   │   └── windows_probe.py      # Windows探測
│   │
│   ├── cli.py                     # 命令列介面
│   ├── config.py                  # 配置管理
│   ├── inventory.py               # VM清單管理
│   ├── checkengine.py             # 檢查引擎
│   ├── reporter.py                # 報告生成器
│   ├── remediation.py             # 修復管理
│   └── sudo_helper.py             # Sudo密碼輔助
│
├── main.py                         # 主程式入口
├── README.md                       # 專案說明文檔
├── requirements.txt                # Python依賴套件
├── requirements-dev.txt            # 開發依賴套件
├── inventory_example.csv           # CSV格式清單範例
├── inventory_example.json          # JSON格式清單範例
└── .gitignore                      # Git忽略文件配置
```

## 核心文件說明

### 主程式
- **main.py**: 程式入口點,處理命令列參數並執行檢查流程

### 配置文件
- **config/default_config.yaml**: 包含所有檢查項目的閾值和策略配置

### 清單範例
- **inventory_example.json**: JSON格式的VM清單範例
- **inventory_example.csv**: CSV格式的VM清單範例

### 文檔
- **README.md**: 專案使用說明和快速開始指南
- **.kiro/specs/**: 詳細的需求、設計和任務文檔

## 輸出目錄
- **output/**: 所有生成的報告文件將保存在此目錄
  - JSON格式報告
  - CSV格式報告(可選)
  - Excel格式報告(可選)

## 開發文檔
- **.kiro/specs/vm-health-checker/**: 包含完整的功能規格
  - requirements.md: 用戶故事和驗收標準
  - design.md: 系統架構和設計決策
  - tasks.md: 實現任務清單

## 注意事項
- output目錄中的報告文件不會被Git追蹤
- 實際的inventory文件(包含敏感信息)應該被排除在版本控制之外
- SSH私鑰文件(.key, .pem)不會被Git追蹤
