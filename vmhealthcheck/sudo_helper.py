"""
Helper functions for sudo command execution
"""


def get_sudo_prefix(sudo_password: str = '') -> str:
    """
    Get sudo command prefix with password handling
    
    Args:
        sudo_password: Optional sudo password
        
    Returns:
        Sudo command prefix string
    """
    if sudo_password:
        # Use -S to read password from stdin, -p "" to suppress password prompt
        return f'echo "{sudo_password}" | sudo -S -p ""'
    else:
        return 'sudo'
