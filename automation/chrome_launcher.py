# ==================== automation/chrome_launcher.py ====================
"""Chrome调试模式启动器"""

import os
import time
import subprocess
from loguru import logger


class ChromeDebugLauncher:
    """Chrome调试模式启动器"""

    @staticmethod
    def launch_chrome_debug(port: int = 9222, startup_url: str = "") -> bool:
        """启动Chrome调试模式"""
        try:
            # Chrome常见安装路径
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%PROGRAMFILES(x86)%\Google\Chrome\Application\chrome.exe"),
            ]

            chrome_exe = None
            for path in chrome_paths:
                if os.path.exists(path):
                    chrome_exe = path
                    break

            if not chrome_exe:
                # 尝试从注册表查找
                try:
                    import winreg
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                         r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe")
                    chrome_exe = winreg.QueryValue(key, None)
                    winreg.CloseKey(key)
                except:
                    pass

            if not chrome_exe:
                raise FileNotFoundError("未找到Chrome浏览器，请手动指定路径")

            # 创建用户数据目录
            user_data_dir = os.path.abspath(f"./chrome_debug_profile_{port}")
            os.makedirs(user_data_dir, exist_ok=True)

            cmd = [
                chrome_exe,
                f"--remote-debugging-port={port}",
                f"--user-data-dir={user_data_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "--start-maximized",
                "--disable-extensions"
            ]

            if startup_url:
                cmd.append(startup_url)

            # 启动进程
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(3)  # 等待启动

            # 检查进程是否存活
            if process.poll() is None:
                logger.success(f"Chrome调试模式启动成功（端口: {port}）")
                return True
            else:
                stdout, stderr = process.communicate()
                logger.error(f"Chrome启动失败: {stderr.decode()}")
                return False

        except Exception as e:
            logger.error(f"启动Chrome调试模式失败: {e}")
            return False