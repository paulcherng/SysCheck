# 集成測試

## 概述

集成測試驗證多個組件協同工作的情況,包括端到端的檢查流程。

## 測試環境需求

### Docker環境

建議使用Docker容器進行集成測試:

```bash
# 啟動測試容器
docker-compose -f tests/integration/docker-compose.yml up -d

# 等待容器啟動完成 (約10秒)
sleep 10

# 運行集成測試 (包括Docker測試)
pytest tests/integration/ --docker -v

# 清理測試環境
docker-compose -f tests/integration/docker-compose.yml down
```

### 測試VM需求

完整的系統測試需要以下環境:
- Ubuntu 22.04 LTS
- Windows Server 2022
- CentOS 8 Stream
- Rocky Linux 9

## 測試場景

### 1. 端到端檢查流程 (test_end_to_end.py)

測試完整的檢查流程:
1. 加載配置和清單
2. 連接到測試VM
3. 執行所有檢查
4. 生成報告
5. 驗證hostname檢索
6. 驗證錯誤處理

### 2. 遠程模式測試 (test_remote_mode.py)

測試遠程模式的各種場景:
- SSH連接到Linux VM
- WinRM連接到Windows VM
- 並發檢查多台VM
- 連接失敗處理

### 3. 本地模式測試 (test_end_to_end.py)

測試本地模式:
- 在當前機器上執行檢查
- 自動檢測OS類型
- 生成本地報告
- Hostname包含在報告中

### 4. Docker容器測試 (test_docker_containers.py)

測試使用Docker容器模擬VM:
- SSH連接到Ubuntu容器
- 完整檢查執行
- Hostname檢索
- Sudo密碼認證
- 密碼不記錄在日誌中

### 5. 域成員身份測試 (test_domain_membership.py)

測試域成員身份檢測:
- Windows域檢測 (真實和模擬)
- Linux域檢測 (realm/sssd)
- 工作組檢測
- 獨立機器檢測
- 域檢查包含在報告中

### 6. 輸出格式測試 (test_output_formats.py)

測試報告生成:
- JSON格式結構和內容
- CSV格式結構和內容
- Excel格式結構和內容
- 多格式數據一致性
- Hostname在所有格式中
- 域成員身份在所有格式中
- 時間戳一致性

## 運行集成測試

```bash
# 運行所有集成測試 (不包括Docker測試)
pytest tests/integration/ -v

# 運行包括Docker測試的所有測試
pytest tests/integration/ --docker -v

# 運行特定測試文件
pytest tests/integration/test_end_to_end.py -v
pytest tests/integration/test_output_formats.py -v
pytest tests/integration/test_domain_membership.py -v

# 運行特定測試類
pytest tests/integration/test_end_to_end.py::TestEndToEndExecution -v

# 運行特定測試方法
pytest tests/integration/test_end_to_end.py::TestEndToEndExecution::test_local_mode_execution -v

# 跳過需要Docker的測試
pytest tests/integration/ -m "not docker" -v

# 只運行Docker測試
pytest tests/integration/ -m "docker" -v

# 運行測試並顯示詳細輸出
pytest tests/integration/ -v -s

# 運行測試並生成覆蓋率報告
pytest tests/integration/ --cov=vmhealthcheck --cov-report=html
```

## 測試數據

集成測試使用的測試數據:
- 動態生成的測試配置
- 臨時目錄用於輸出文件
- 模擬的VM檢查結果
- Docker容器作為測試VM

## 測試覆蓋範圍

集成測試覆蓋以下需求:

### Requirement 20: VM Hostname Reporting
- ✅ Hostname檢索從本地和遠程VM
- ✅ Hostname包含在JSON報告中
- ✅ Hostname包含在CSV報告中
- ✅ Hostname包含在Excel報告中
- ✅ 無法檢索時返回"unknown"

### Requirement 21: Linux Sudo Password Support
- ✅ Sudo密碼認證
- ✅ Sudo命令執行
- ✅ 密碼不記錄在日誌中
- ✅ 認證失敗處理

### Requirement 22: Domain Membership Verification
- ✅ Windows域檢測
- ✅ Linux域檢測 (realm/sssd)
- ✅ 域成員身份在報告中
- ✅ 工作組和獨立機器檢測

### Requirement 23: Report Output Format Configuration
- ✅ JSON格式生成
- ✅ CSV格式生成
- ✅ Excel格式生成
- ✅ 多格式同時生成
- ✅ 數據一致性驗證

## Docker測試設置

Docker Compose配置提供:
- Ubuntu 22.04容器 (端口2222)
- CentOS 8容器 (端口2223)
- SSH服務器配置
- 測試用戶 (testuser/testpass)
- Sudo權限配置

## 注意事項

1. **執行時間**: 集成測試需要較長時間運行 (2-5分鐘)
2. **網絡連接**: 某些測試需要網絡連接
3. **Docker要求**: Docker測試需要Docker和Docker Compose
4. **權限**: 某些測試可能需要管理員權限
5. **隔離**: 測試在隔離環境中運行,不會影響系統
6. **清理**: 測試自動清理臨時文件和連接

## 故障排除

### Docker容器無法啟動
```bash
# 檢查Docker服務狀態
docker ps

# 查看容器日誌
docker-compose -f tests/integration/docker-compose.yml logs

# 重新構建容器
docker-compose -f tests/integration/docker-compose.yml up -d --force-recreate
```

### SSH連接失敗
```bash
# 測試SSH連接
ssh -p 2222 testuser@localhost

# 檢查容器SSH服務
docker exec vmhealthcheck-ubuntu-test ps aux | grep sshd
```

### 測試失敗
```bash
# 運行單個測試以獲取詳細輸出
pytest tests/integration/test_docker_containers.py::TestDockerContainerIntegration::test_ssh_connection_to_ubuntu_container -v -s

# 檢查測試日誌
pytest tests/integration/ -v --log-cli-level=DEBUG
```
