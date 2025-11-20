"""
Unit tests for VM inventory loading
"""
import pytest
import tempfile
import os
import json
import csv
from vmhealthcheck.inventory import VMInventory, VMEntry, load_inventory


def test_load_json_inventory():
    """Test loading a valid JSON inventory file"""
    inventory_data = [
        {
            "vm_id": "vm-001",
            "display_name": "Test VM 1",
            "os_type": "linux",
            "os_distro": "ubuntu",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.100",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        },
        {
            "vm_id": "vm-002",
            "display_name": "Test VM 2",
            "os_type": "windows",
            "os_distro": "windows",
            "env_type": "azure",
            "host_or_ip": "192.168.1.101",
            "port": 5986,
            "auth_method": "password",
            "username": "administrator",
            "password_or_key": "password456",
            "ntp_policy_group": "default",
            "av_product": "Windows Defender",
            "log_policy_group": "default",
            "sudo_password": ""
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(inventory_data, f)
        inventory_file = f.name
    
    try:
        inventory = load_inventory(inventory_file)
        
        assert inventory is not None
        assert len(inventory.vms) == 2
        assert inventory.vms[0].vm_id == "vm-001"
        assert inventory.vms[0].os_type == "linux"
        assert inventory.vms[1].vm_id == "vm-002"
        assert inventory.vms[1].os_type == "windows"
    finally:
        os.unlink(inventory_file)


def test_load_csv_inventory():
    """Test loading a valid CSV inventory file"""
    csv_content = """vm_id,display_name,os_type,os_distro,env_type,host_or_ip,port,auth_method,username,password_or_key,ntp_policy_group,av_product,log_policy_group,sudo_password
vm-001,Test VM 1,linux,ubuntu,onprem,192.168.1.100,22,password,admin,password123,default,ClamAV,default,
vm-002,Test VM 2,windows,windows,azure,192.168.1.101,5986,password,administrator,password456,default,Windows Defender,default,
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as f:
        f.write(csv_content)
        inventory_file = f.name
    
    try:
        inventory = load_inventory(inventory_file)
        
        assert inventory is not None
        assert len(inventory.vms) == 2
        assert inventory.vms[0].vm_id == "vm-001"
        assert inventory.vms[1].vm_id == "vm-002"
    finally:
        os.unlink(inventory_file)


def test_load_invalid_os_type():
    """Test that invalid os_type entries are skipped"""
    inventory_data = [
        {
            "vm_id": "vm-001",
            "display_name": "Valid VM",
            "os_type": "linux",
            "os_distro": "ubuntu",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.100",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        },
        {
            "vm_id": "vm-002",
            "display_name": "Invalid VM",
            "os_type": "macos",  # Invalid
            "os_distro": "macos",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.101",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "",
            "log_policy_group": "default",
            "sudo_password": ""
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(inventory_data, f)
        inventory_file = f.name
    
    try:
        inventory = load_inventory(inventory_file)
        
        # Should only load valid VM
        assert len(inventory.vms) == 1
        assert inventory.vms[0].vm_id == "vm-001"
    finally:
        os.unlink(inventory_file)


def test_load_invalid_env_type():
    """Test that invalid env_type entries are skipped"""
    inventory_data = [
        {
            "vm_id": "vm-001",
            "display_name": "Valid VM",
            "os_type": "linux",
            "os_distro": "ubuntu",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.100",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        },
        {
            "vm_id": "vm-002",
            "display_name": "Invalid VM",
            "os_type": "linux",
            "os_distro": "ubuntu",
            "env_type": "gcp",  # Invalid
            "host_or_ip": "192.168.1.101",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(inventory_data, f)
        inventory_file = f.name
    
    try:
        inventory = load_inventory(inventory_file)
        
        # Should only load valid VM
        assert len(inventory.vms) == 1
        assert inventory.vms[0].vm_id == "vm-001"
    finally:
        os.unlink(inventory_file)


def test_load_missing_required_fields():
    """Test that entries with missing required fields are skipped"""
    inventory_data = [
        {
            "vm_id": "vm-001",
            "display_name": "Valid VM",
            "os_type": "linux",
            "os_distro": "ubuntu",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.100",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        },
        {
            "vm_id": "vm-002",
            "display_name": "Invalid VM",
            # Missing os_type
            "os_distro": "ubuntu",
            "env_type": "onprem",
            "host_or_ip": "192.168.1.101",
            "port": 22,
            "auth_method": "password",
            "username": "admin",
            "password_or_key": "password123",
            "ntp_policy_group": "default",
            "av_product": "ClamAV",
            "log_policy_group": "default",
            "sudo_password": ""
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(inventory_data, f)
        inventory_file = f.name
    
    try:
        inventory = load_inventory(inventory_file)
        
        # Should only load valid VM
        assert len(inventory.vms) == 1
        assert inventory.vms[0].vm_id == "vm-001"
    finally:
        os.unlink(inventory_file)


def test_load_nonexistent_inventory():
    """Test loading a non-existent inventory file"""
    with pytest.raises(FileNotFoundError):
        load_inventory("nonexistent_inventory.json")


def test_load_invalid_json():
    """Test loading an invalid JSON file"""
    invalid_json = "{ invalid json content"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(invalid_json)
        inventory_file = f.name
    
    try:
        with pytest.raises(Exception):  # Should raise JSON decode error
            load_inventory(inventory_file)
    finally:
        os.unlink(inventory_file)
