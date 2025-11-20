# VM Inventory 配置指南

## 概述

VM Inventory文件是VM Health Checker的核心配置文件,用於定義需要檢查的虛擬機器清單及其連接信息。本文檔詳細說明每個欄位的用途、可接受的值和配置範例。

## 文件格式

支援兩種格式:
- **JSON格式** (推薦): `inventory.json`
- **CSV格式**: `inventory.csv`

## JSON格式結構

```json
[
  {
    "vm_id": "唯一識別碼",
    "display_name": "顯示名稱",
    "os_type": "作業系統類型",
    "os_distro": "作業系統發行版",
    "env_type": "環境類型",
    "host_or_ip": "主機名稱或IP位址",
    "port": 連接埠號,
    "auth_method": "認證方式",
    "username": "登入帳號",
    "password_or_key": "密碼或金鑰路徑",
    "ntp_policy_group": "NTP策略群組",
    "av_product": "防毒軟體產品",
    "log_policy_group": "日誌策略群組",
    "sudo_password": "sudo密碼"
  }
]
```

## 欄位詳細說明

### 1. vm_id (必填)

**說明**: VM的唯一識別碼,用於在報告中識別VM

**類型**: 字串

**規則**:
- 必須唯一
- 建議使用英數字和連字符
- 不建議使用空格或特殊字符

**範例**:
```json
"vm_id": "web-server-01"
"vm_id": "db-prod-001"
"vm_id": "app-dev-vm-01"
```

---

### 2. display_name (必填)

**說明**: VM的顯示名稱,用於報告中的可讀性

**類型**: 字串

**規則**:
- 可以包含空格和中文
- 建議使用有意義的描述性名稱

**範例**:
```json
"display_name": "Production Web Server"
"display_name": "資料庫伺服器 - 生產環境"
"display_name": "App Server 01 (Development)"
```

---

### 3. os_type (必填)

**說明**: 作業系統類型

**類型**: 字串

**可接受的值**:
- `"linux"` - Linux作業系統
- `"windows"` - Windows作業系統

**範例**:
```json
"os_type": "linux"
"os_type": "windows"
```

**注意**: 此欄位區分大小寫,必須使用小寫

---

### 4. os_distro (必填)

**說明**: 作業系統發行版或版本

**類型**: 字串

**Linux可接受的值**:
- `"ubuntu"` - Ubuntu
- `"centos"` - CentOS
- `"rhel"` - Red Hat Enterprise Linux
- `"rocky"` - Rocky Linux
- `"debian"` - Debian
- `"sles"` - SUSE Linux Enterprise Server

**Windows可接受的值**:
- `"windows"` - Windows Server (通用)
- `"windows2019"` - Windows Server 2019
- `"windows2022"` - Windows Server 2022

**範例**:
```json
"os_distro": "ubuntu"
"os_distro": "centos"
"os_distro": "windows2022"
```

---

### 5. env_type (必填)

**說明**: VM所在的環境類型

**類型**: 字串

**可接受的值**:
- `"onprem"` - 本地機房 (On-Premises)
- `"azure"` - Microsoft Azure雲端
- `"aws"` - Amazon Web Services雲端

**範例**:
```json
"env_type": "onprem"
"env_type": "azure"
"env_type": "aws"
```

**連接方式說明**:
- `onprem`: 使用SSH (Linux) 或 WinRM (Windows)
- `azure`: 可使用SSH/WinRM直連或Azure SDK
- `aws`: 可使用SSH直連或AWS SSM Session Manager

---

### 6. host_or_ip (必填)

**說明**: VM的主機名稱或IP位址

**類型**: 字串

**格式**:
- IPv4位址: `192.168.1.100`
- IPv6位址: `2001:db8::1`
- 主機名稱: `server.example.com`
- FQDN: `web01.prod.company.com`

**範例**:
```json
"host_or_ip": "192.168.1.100"
"host_or_ip": "web-server.internal.local"
"host_or_ip": "vm-prod-01.eastus.cloudapp.azure.com"
```

**特殊情況**:
- AWS SSM: 使用 `"localhost"` 並配合適當的port設定
- Azure Run Command: 可使用VM的公共IP或私有IP

---

### 7. port (必填)

**說明**: 連接埠號

**類型**: 整數

**常用值**:
- `22` - SSH (Linux)
- `5985` - WinRM HTTP (Windows)
- `5986` - WinRM HTTPS (Windows, 推薦)
- `0` - 本地模式或特殊連接方式

**範例**:
```json
"port": 22
"port": 5986
"port": 2222
```

**建議**:
- Linux: 使用SSH port 22 (或自定義SSH port)
- Windows: 使用WinRM HTTPS port 5986 (更安全)

---

### 8. auth_method (必填)

**說明**: 認證方式

**類型**: 字串

**可接受的值**:
- `"password"` - 密碼認證
- `"key"` - SSH金鑰認證 (僅Linux)
- `"ssh_key"` - SSH金鑰認證 (別名)

**範例**:
```json
"auth_method": "password"
"auth_method": "key"
"auth_method": "ssh_key"
```

**說明**:
- Linux: 支援 `password` 和 `key`/`ssh_key`
- Windows: 僅支援 `password`

---

### 9. username (必填)

**說明**: 登入帳號

**類型**: 字串

**範例**:
```json
"username": "admin"
"username": "ubuntu"
"username": "Administrator"
"username": "DOMAIN\\admin"
```

**建議**:
- Linux: 使用具有sudo權限的帳號
- Windows: 使用管理員帳號或具有足夠權限的網域帳號
- 網域帳號格式: `DOMAIN\\username` 或 `username@domain.com`

---

### 10. password_or_key (必填)

**說明**: 密碼或SSH金鑰檔案路徑

**類型**: 字串

**格式**:
- **密碼認證**: 直接填寫密碼
- **金鑰認證**: 填寫金鑰檔案的完整路徑

**範例**:

**密碼認證**:
```json
"password_or_key": "MySecurePassword123!"
```

**金鑰認證**:
```json
"password_or_key": "/home/user/.ssh/id_rsa"
"password_or_key": "C:\\Users\\Admin\\.ssh\\private_key.pem"
"password_or_key": "./keys/vm-key.pem"
```

**安全建議**:
- 優先使用SSH金鑰而非密碼
- 確保inventory文件權限受到保護 (chmod 600)
- 定期輪換密碼
- 不要將inventory文件提交到版本控制系統

---

### 11. ntp_policy_group (必填)

**說明**: NTP策略群組名稱

**類型**: 字串

**用途**: 用於識別VM應遵循的NTP策略 (目前主要用於記錄,檢查邏輯使用config中的approved_servers)

**常用值**:
- `"default"` - 預設策略
- `"production"` - 生產環境策略
- `"development"` - 開發環境策略

**範例**:
```json
"ntp_policy_group": "default"
"ntp_policy_group": "production"
```

---

### 12. av_product (必填)

**說明**: 預期安裝的防毒軟體產品

**類型**: 字串

**Linux可接受的值**:
- `"clamav"` - ClamAV
- `"eset"` - ESET NOD32
- `""` - 空字串表示不檢查防毒軟體

**Windows可接受的值**:
- `"defender"` - Windows Defender
- `"eset"` - ESET NOD32
- `""` - 空字串表示不檢查防毒軟體

**範例**:
```json
"av_product": "clamav"
"av_product": "eset"
"av_product": "defender"
"av_product": ""
```

**注意**: 
- 如果VM未安裝防毒軟體,使用空字串 `""`
- 檢查會根據此欄位決定使用哪種檢測方式

---

### 13. log_policy_group (必填)

**說明**: 日誌策略群組名稱

**類型**: 字串

**用途**: 用於識別VM應遵循的日誌保留策略 (目前主要用於記錄,檢查邏輯使用config中的log_retention_days)

**常用值**:
- `"default"` - 預設策略 (180天)
- `"extended"` - 延長保留策略
- `"minimal"` - 最小保留策略

**範例**:
```json
"log_policy_group": "default"
"log_policy_group": "extended"
```

---

### 14. sudo_password (選填)

**說明**: Linux系統的sudo密碼

**類型**: 字串

**用途**: 
- 用於執行需要提升權限的命令
- 僅Linux系統需要
- Windows系統應設為空字串

**範例**:
```json
"sudo_password": "MySudoPassword123"
"sudo_password": ""
```

**何時需要**:
- 當登入帳號需要sudo密碼才能執行特權命令時
- 某些檢查項目需要root權限 (如查看系統日誌、防毒軟體狀態等)

**安全建議**:
- 僅在必要時提供
- 確保inventory文件受到嚴格的權限保護
- 考慮使用無密碼sudo (配置sudoers文件)

---

## 完整範例

### 範例 1: On-Premises Linux (SSH金鑰認證)

```json
{
  "vm_id": "web-prod-01",
  "display_name": "Production Web Server 01",
  "os_type": "linux",
  "os_distro": "ubuntu",
  "env_type": "onprem",
  "host_or_ip": "192.168.1.100",
  "port": 22,
  "auth_method": "key",
  "username": "ubuntu",
  "password_or_key": "/home/admin/.ssh/web-server-key.pem",
  "ntp_policy_group": "production",
  "av_product": "clamav",
  "log_policy_group": "default",
  "sudo_password": "ubuntu_sudo_pass"
}
```

### 範例 2: On-Premises Linux (密碼認證)

```json
{
  "vm_id": "db-prod-01",
  "display_name": "Production Database Server",
  "os_type": "linux",
  "os_distro": "centos",
  "env_type": "onprem",
  "host_or_ip": "192.168.1.200",
  "port": 22,
  "auth_method": "password",
  "username": "admin",
  "password_or_key": "SecurePassword123!",
  "ntp_policy_group": "production",
  "av_product": "eset",
  "log_policy_group": "extended",
  "sudo_password": "admin_sudo_pass"
}
```

### 範例 3: On-Premises Windows

```json
{
  "vm_id": "app-prod-01",
  "display_name": "Production Application Server",
  "os_type": "windows",
  "os_distro": "windows2022",
  "env_type": "onprem",
  "host_or_ip": "192.168.1.300",
  "port": 5986,
  "auth_method": "password",
  "username": "Administrator",
  "password_or_key": "AdminPassword123!",
  "ntp_policy_group": "production",
  "av_product": "defender",
  "log_policy_group": "default",
  "sudo_password": ""
}
```

### 範例 4: Azure Linux VM

```json
{
  "vm_id": "azure-web-01",
  "display_name": "Azure Web Server",
  "os_type": "linux",
  "os_distro": "ubuntu",
  "env_type": "azure",
  "host_or_ip": "web-vm.eastus.cloudapp.azure.com",
  "port": 22,
  "auth_method": "key",
  "username": "azureuser",
  "password_or_key": "/home/admin/.ssh/azure-key.pem",
  "ntp_policy_group": "default",
  "av_product": "clamav",
  "log_policy_group": "default",
  "sudo_password": ""
}
```

### 範例 5: AWS Linux VM (SSH直連)

```json
{
  "vm_id": "aws-app-01",
  "display_name": "AWS Application Server",
  "os_type": "linux",
  "os_distro": "ubuntu",
  "env_type": "aws",
  "host_or_ip": "ec2-54-123-45-67.compute-1.amazonaws.com",
  "port": 22,
  "auth_method": "key",
  "username": "ec2-user",
  "password_or_key": "/home/admin/.ssh/aws-key.pem",
  "ntp_policy_group": "default",
  "av_product": "",
  "log_policy_group": "default",
  "sudo_password": ""
}
```

### 範例 6: AWS Linux VM (SSM Session Manager)

```json
{
  "vm_id": "aws-private-01",
  "display_name": "AWS Private Instance",
  "os_type": "linux",
  "os_distro": "ubuntu",
  "env_type": "aws",
  "host_or_ip": "localhost",
  "port": 0,
  "auth_method": "key",
  "username": "ec2-user",
  "password_or_key": "",
  "ntp_policy_group": "default",
  "av_product": "",
  "log_policy_group": "default",
  "sudo_password": ""
}
```

### 範例 7: 網域加入的Windows Server

```json
{
  "vm_id": "dc-prod-01",
  "display_name": "Domain Controller",
  "os_type": "windows",
  "os_distro": "windows2022",
  "env_type": "onprem",
  "host_or_ip": "dc01.company.local",
  "port": 5986,
  "auth_method": "password",
  "username": "COMPANY\\admin",
  "password_or_key": "DomainAdminPass123!",
  "ntp_policy_group": "production",
  "av_product": "defender",
  "log_policy_group": "extended",
  "sudo_password": ""
}
```

## 多VM清單範例

```json
[
  {
    "vm_id": "web-01",
    "display_name": "Web Server 01",
    "os_type": "linux",
    "os_distro": "ubuntu",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.10",
    "port": 22,
    "auth_method": "key",
    "username": "ubuntu",
    "password_or_key": "/keys/web-key.pem",
    "ntp_policy_group": "default",
    "av_product": "clamav",
    "log_policy_group": "default",
    "sudo_password": "sudo_pass"
  },
  {
    "vm_id": "db-01",
    "display_name": "Database Server 01",
    "os_type": "linux",
    "os_distro": "centos",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.20",
    "port": 22,
    "auth_method": "password",
    "username": "admin",
    "password_or_key": "DbPassword123",
    "ntp_policy_group": "default",
    "av_product": "eset",
    "log_policy_group": "extended",
    "sudo_password": "sudo_pass"
  },
  {
    "vm_id": "app-01",
    "display_name": "Application Server 01",
    "os_type": "windows",
    "os_distro": "windows2022",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.30",
    "port": 5986,
    "auth_method": "password",
    "username": "Administrator",
    "password_or_key": "AppAdminPass123",
    "ntp_policy_group": "default",
    "av_product": "defender",
    "log_policy_group": "default",
    "sudo_password": ""
  }
]
```

## CSV格式

CSV格式的欄位順序和名稱必須與JSON格式一致:

```csv
vm_id,display_name,os_type,os_distro,env_type,host_or_ip,port,auth_method,username,password_or_key,ntp_policy_group,av_product,log_policy_group,sudo_password
web-01,Web Server 01,linux,ubuntu,onprem,192.168.1.10,22,key,ubuntu,/keys/web-key.pem,default,clamav,default,sudo_pass
db-01,Database Server 01,linux,centos,onprem,192.168.1.20,22,password,admin,DbPassword123,default,eset,extended,sudo_pass
app-01,Application Server 01,windows,windows2022,onprem,192.168.1.30,5986,password,Administrator,AppAdminPass123,default,defender,default,
```

**CSV注意事項**:
- 第一行必須是欄位名稱
- 使用UTF-8編碼
- 如果欄位值包含逗號,需要用雙引號包圍
- 空值可以留空但不能省略逗號

## 驗證清單

在使用inventory文件前,請確認:

- [ ] 所有必填欄位都已填寫
- [ ] `os_type` 只使用 `linux` 或 `windows`
- [ ] `env_type` 只使用 `onprem`, `azure`, 或 `aws`
- [ ] `vm_id` 在整個清單中是唯一的
- [ ] IP位址或主機名稱可以從執行機器訪問
- [ ] 連接埠號正確 (SSH: 22, WinRM: 5986)
- [ ] 認證方式與提供的憑證匹配
- [ ] SSH金鑰檔案路徑正確且檔案存在
- [ ] 檔案權限已設置 (建議 chmod 600)

## 安全最佳實踐

1. **檔案權限**:
   ```bash
   # Linux
   chmod 600 inventory.json
   
   # Windows
   # 使用檔案屬性設置,只允許當前用戶訪問
   ```

2. **版本控制**:
   - 不要將inventory文件提交到Git
   - 在`.gitignore`中添加: `inventory*.json`, `inventory*.csv`

3. **憑證管理**:
   - 優先使用SSH金鑰而非密碼
   - 定期輪換密碼
   - 使用強密碼 (至少12字符,包含大小寫字母、數字和特殊字符)
   - 考慮使用密鑰管理系統 (如HashiCorp Vault)

4. **加密**:
   - 考慮對inventory文件進行加密存儲
   - 使用加密的網絡連接 (SSH, WinRM HTTPS)

5. **最小權限原則**:
   - 只授予必要的權限
   - 避免使用root或Administrator帳號 (除非必要)
   - 使用專用的服務帳號

## 故障排除

### 連接失敗

**問題**: 無法連接到VM

**檢查項目**:
1. IP位址或主機名稱是否正確
2. 連接埠是否正確
3. 防火牆是否允許連接
4. SSH/WinRM服務是否運行
5. 網絡連接是否正常

### 認證失敗

**問題**: 認證失敗

**檢查項目**:
1. 用戶名和密碼是否正確
2. SSH金鑰檔案路徑是否正確
3. SSH金鑰權限是否正確 (應為600)
4. 帳號是否被鎖定或過期
5. 網域帳號格式是否正確

### 權限不足

**問題**: 命令執行失敗,權限不足

**解決方案**:
1. Linux: 提供正確的`sudo_password`
2. Windows: 使用管理員帳號
3. 確認帳號具有必要的權限

### 欄位驗證失敗

**問題**: VM被跳過,日誌顯示驗證失敗

**檢查項目**:
1. 所有必填欄位是否都已填寫
2. `os_type`和`env_type`的值是否正確
3. JSON格式是否正確 (使用JSON驗證工具)
4. CSV格式是否正確 (欄位數量是否匹配)

## 相關文檔

- 快速開始指南: `QUICKSTART.md`
- 部署指南: `DEPLOYMENT.md`
- 配置文件說明: `config/default_config.yaml`
- 專案結構: `PROJECT_STRUCTURE.md`
