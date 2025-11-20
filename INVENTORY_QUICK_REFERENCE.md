# VM Inventory 快速參考

## 欄位快速查詢表

| 欄位名稱 | 必填 | 類型 | 可接受的值 |
|---------|------|------|-----------|
| `vm_id` | ✅ | 字串 | 任意唯一識別碼 |
| `display_name` | ✅ | 字串 | 任意顯示名稱 |
| `os_type` | ✅ | 字串 | `linux`, `windows` |
| `os_distro` | ✅ | 字串 | `ubuntu`, `centos`, `rhel`, `rocky`, `debian`, `sles`, `windows`, `windows2019`, `windows2022` |
| `env_type` | ✅ | 字串 | `onprem`, `azure`, `aws` |
| `host_or_ip` | ✅ | 字串 | IP位址或主機名稱 |
| `port` | ✅ | 整數 | `22` (SSH), `5985` (WinRM HTTP), `5986` (WinRM HTTPS) |
| `auth_method` | ✅ | 字串 | `password`, `key`, `ssh_key` |
| `username` | ✅ | 字串 | 登入帳號 |
| `password_or_key` | ✅ | 字串 | 密碼或金鑰檔案路徑 |
| `ntp_policy_group` | ✅ | 字串 | `default`, `production`, `development` 或自定義 |
| `av_product` | ✅ | 字串 | `clamav`, `eset`, `defender`, `""` (空字串) |
| `log_policy_group` | ✅ | 字串 | `default`, `extended`, `minimal` 或自定義 |
| `sudo_password` | ⭕ | 字串 | sudo密碼或 `""` (空字串) |

## 常用組合

### Linux VM (SSH金鑰)
```json
{
  "os_type": "linux",
  "os_distro": "ubuntu",
  "port": 22,
  "auth_method": "key",
  "password_or_key": "/path/to/key.pem",
  "sudo_password": "your_sudo_password"
}
```

### Linux VM (密碼)
```json
{
  "os_type": "linux",
  "os_distro": "centos",
  "port": 22,
  "auth_method": "password",
  "password_or_key": "your_password",
  "sudo_password": "your_sudo_password"
}
```

### Windows VM
```json
{
  "os_type": "windows",
  "os_distro": "windows2022",
  "port": 5986,
  "auth_method": "password",
  "password_or_key": "your_password",
  "sudo_password": ""
}
```

## 環境類型說明

| 環境類型 | 說明 | 連接方式 |
|---------|------|---------|
| `onprem` | 本地機房 | SSH (Linux) / WinRM (Windows) |
| `azure` | Azure雲端 | SSH/WinRM 直連或 Azure SDK |
| `aws` | AWS雲端 | SSH 直連或 SSM Session Manager |

## 防毒軟體產品

| 產品名稱 | 適用系統 | 值 |
|---------|---------|-----|
| ClamAV | Linux | `clamav` |
| ESET NOD32 | Linux/Windows | `eset` |
| Windows Defender | Windows | `defender` |
| 不檢查 | 任意 | `""` (空字串) |

## 常見連接埠

| 服務 | 連接埠 | 說明 |
|-----|-------|------|
| SSH | 22 | Linux標準SSH |
| WinRM HTTP | 5985 | Windows (不建議) |
| WinRM HTTPS | 5986 | Windows (建議) |
| 自定義SSH | 2222, 2200等 | 自定義SSH埠 |

## 最小範例

```json
[
  {
    "vm_id": "vm-01",
    "display_name": "Test VM",
    "os_type": "linux",
    "os_distro": "ubuntu",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.100",
    "port": 22,
    "auth_method": "password",
    "username": "admin",
    "password_or_key": "password123",
    "ntp_policy_group": "default",
    "av_product": "clamav",
    "log_policy_group": "default",
    "sudo_password": "sudo_pass"
  }
]
```

## 驗證檢查清單

使用前請確認:

- [ ] `os_type` 只能是 `linux` 或 `windows`
- [ ] `env_type` 只能是 `onprem`, `azure`, 或 `aws`
- [ ] Linux使用port `22`, Windows使用port `5986`
- [ ] `auth_method` 與 `password_or_key` 內容匹配
- [ ] SSH金鑰檔案路徑正確且檔案存在
- [ ] 所有`vm_id`在清單中唯一
- [ ] Windows的`sudo_password`設為空字串 `""`

## 安全提醒

⚠️ **重要**: 
- 設置檔案權限: `chmod 600 inventory.json`
- 不要提交到版本控制系統
- 優先使用SSH金鑰而非密碼
- 定期輪換密碼

## 完整文檔

詳細說明請參考: **[INVENTORY_GUIDE.md](INVENTORY_GUIDE.md)**
