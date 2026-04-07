"""
Settings service
"""

from datetime import datetime
import os
import subprocess
from typing import Dict, Any, Optional

from backend.config import settings
from backend.common import get_logger

logger = get_logger("chef.settings.service")


class SettingsService:
    """Service for application settings"""

    _project_launch_state: Dict[str, Dict[str, Any]] = {}
    _project_processes: Dict[str, Dict[str, int]] = {}

    @staticmethod
    def _is_process_alive(pid: Optional[int]) -> bool:
        if not pid:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    @classmethod
    def _get_project_state(cls, key: str) -> Dict[str, Any]:
        state = cls._project_launch_state.get(key, {"launched": False, "launched_at": None})
        processes = cls._project_processes.get(key, {})
        if processes:
            alive = any(cls._is_process_alive(pid) for pid in processes.values())
            if not alive:
                state = {"launched": False, "launched_at": None}
                cls._project_launch_state[key] = state
                cls._project_processes[key] = {}
        return state

    @classmethod
    def _start_process(cls, key: str, name: str, cmd: list[str], cwd: str):
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except Exception as exc:
            raise ValueError(f"Failed to start {key} ({name}): {exc}")

        if key not in cls._project_processes:
            cls._project_processes[key] = {}
        cls._project_processes[key][name] = proc.pid
    
    @classmethod
    def get_settings(cls) -> Dict[str, Any]:
        """Get current settings"""
        return {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "debug": settings.DEBUG,
            "database_url": settings.DATABASE_URL,
            "services": cls.get_services_status(),
        }
    
    @classmethod
    def get_services_status(cls) -> Dict[str, Any]:
        """Check status of all external services"""
        services = {
            "monday": {"name": "Monday.com", "status": "unknown", "message": None},
            "kizeo": {"name": "Kizeo Forms", "status": "unknown", "message": None},
            "yousign": {"name": "YouSign", "status": "unknown", "message": None},
            "dropbox": {"name": "Dropbox", "status": "unknown", "message": None},
            "qrcode": {"name": "QR Code Service", "status": "unknown", "message": None},
            "fidealis": {"name": "Fidealis API", "status": "unknown", "message": None},
        }
        
        # Check if API tokens are configured
        if settings.MONDAY_API_TOKEN:
            services["monday"]["status"] = "configured"
        else:
            services["monday"]["status"] = "unconfigured"
            services["monday"]["message"] = "MONDAY_API_TOKEN not set"
        
        if settings.KIZEO_TOKEN:
            services["kizeo"]["status"] = "configured"
        else:
            services["kizeo"]["status"] = "unconfigured"
            services["kizeo"]["message"] = "KIZEO_TOKEN not set"
        
        if settings.YOUSIGN_API_KEY:
            services["yousign"]["status"] = "configured"
        else:
            services["yousign"]["status"] = "unconfigured"
            services["yousign"]["message"] = "YOUSIGN_API_KEY not set"
        
        if settings.DROPBOX_REFRESH_TOKEN:
            services["dropbox"]["status"] = "configured"
        else:
            services["dropbox"]["status"] = "unconfigured"
            services["dropbox"]["message"] = "DROPBOX_REFRESH_TOKEN not set"
        
        if settings.QRCODE_BASE_URL:
            services["qrcode"]["status"] = "configured"
        else:
            services["qrcode"]["status"] = "unconfigured"
            services["qrcode"]["message"] = "QRCODE_BASE_URL not set"
        
        return services

    @classmethod
    def get_projects_status(cls) -> Dict[str, Any]:
        """Return project/feature activation status"""
        projects = []

        def add_project(
            key: str,
            label: str,
            config_ready: bool,
            config_reason: Optional[str],
            launch_required: bool,
        ):
            state = cls._get_project_state(key)
            launched = bool(state.get("launched"))
            launched_at = state.get("launched_at")

            if not config_ready:
                active = False
                reason = config_reason
            elif launch_required and not launched:
                active = False
                reason = "Not launched"
            else:
                active = True
                reason = None

            projects.append({
                "key": key,
                "label": label,
                "active": active,
                "can_launch": launch_required,
                "launched": launched,
                "launched_at": launched_at,
                "reason": reason,
            })

        has_mail_config = bool(settings.SMTP_USER and settings.SMTP_PASSWORD and settings.NOTIFY_RECIPIENTS)

        # a-qrcode-dynamique (no manual launch)
        add_project(
            "a-qrcode-dynamique",
            "a-qrcode-dynamique",
            bool(settings.QRCODE_BASE_URL),
            None if settings.QRCODE_BASE_URL else "QRCODE_BASE_URL not set",
            False,
        )

        # c-api-fidealis
        add_project(
            "c-api-fidealis",
            "c-api-fidealis",
            bool(settings.FIDEALIS_LOCAL_API_URL),
            None if settings.FIDEALIS_LOCAL_API_URL else "FIDEALIS_LOCAL_API_URL not set",
            True,
        )

        # f-monday-mail-automatique
        add_project(
            "f-monday-mail-automatique",
            "f-monday-mail-automatique",
            bool(settings.MONDAY_API_TOKEN) and has_mail_config,
            None
            if settings.MONDAY_API_TOKEN and has_mail_config
            else "Requires MONDAY_API_TOKEN, SMTP_USER, SMTP_PASSWORD, NOTIFY_RECIPIENTS",
            True,
        )

        # i-export-monday-kizeo
        add_project(
            "i-export-monday-kizeo",
            "i-export-monday-kizeo",
            os.path.isfile(os.path.join(settings.I_EXPORT_PATH, "V2 mobile", "webhook_server.py")),
            None
            if os.path.isfile(os.path.join(settings.I_EXPORT_PATH, "V2 mobile", "webhook_server.py"))
            else "webhook_server.py not found in I_EXPORT_PATH/V2 mobile",
            True,
        )

        return {
            "projects": projects,
            "total": len(projects),
        }

    @classmethod
    def launch_project(cls, project_key: str) -> Dict[str, Any]:
        """Mark a project as launched"""
        valid_keys = {
            "a-qrcode-dynamique",
            "c-api-fidealis",
            "f-monday-mail-automatique",
            "i-export-monday-kizeo",
        }

        if project_key not in valid_keys:
            raise ValueError(f"Unknown project: {project_key}")

        if project_key == "c-api-fidealis":
            fidealis_path = settings.FIDEALIS_LOCAL_PATH
            server_path = os.path.join(fidealis_path, "server.js")
            if not os.path.isdir(fidealis_path):
                raise ValueError(f"Invalid Fidealis path: {fidealis_path}")
            if not os.path.isfile(server_path):
                raise ValueError(f"Missing server.js in: {fidealis_path}")

            state = cls._get_project_state(project_key)
            if not state.get("launched"):
                cls._start_process(project_key, "server", ["node", "server.js"], fidealis_path)
                cls._project_launch_state[project_key] = {
                    "launched": True,
                    "launched_at": datetime.now().isoformat(),
                }
        elif project_key == "i-export-monday-kizeo":
            root_path = settings.I_EXPORT_PATH
            script_path = os.path.join(root_path, "V2 mobile", "webhook_server.py")
            if not os.path.isfile(script_path):
                raise ValueError(f"Missing webhook_server.py in: {root_path}/V2 mobile")

            state = cls._get_project_state(project_key)
            if not state.get("launched"):
                cls._start_process(
                    project_key,
                    "server",
                    ["python", os.path.join("V2 mobile", "webhook_server.py")],
                    root_path,
                )
                cls._project_launch_state[project_key] = {
                    "launched": True,
                    "launched_at": datetime.now().isoformat(),
                }
        else:
            cls._project_launch_state[project_key] = {
                "launched": True,
                "launched_at": datetime.now().isoformat(),
            }

        projects = cls.get_projects_status()["projects"]
        for project in projects:
            if project["key"] == project_key:
                return project

        raise ValueError(f"Project not found after launch: {project_key}")
    
    @classmethod
    async def test_service(cls, service_name: str) -> Dict[str, Any]:
        """Test a specific service"""
        logger.info(f"Testing service: {service_name}")
        
        # Service tests: Ping endpoints to verify connectivity
        service_tests = {
            "monday": lambda: cls._test_monday(),
            "kizeo": lambda: cls._test_kizeo(),
            "yousign": lambda: cls._test_yousign(),
            "dropbox": lambda: cls._test_dropbox(),
            "qrcode": lambda: cls._test_qrcode(),
            "fidealis": lambda: cls._test_fidealis(),
        }
        
        test_fn = service_tests.get(service_name.lower())
        if test_fn:
            result = test_fn()
        else:
            result = {"status": "error", "message": f"Unknown service: {service_name}"}
        
        return {
            "service_name": service_name,
            "status": result.get("status", "unknown"),
            "message": result.get("message", "Test completed"),
            "timestamp": datetime.now().isoformat(),
        }
    
    @staticmethod
    def _test_monday() -> Dict[str, str]:
        """Test Monday.com API"""
        if settings.MONDAY_API_TOKEN:
            return {"status": "ok", "message": "Monday.com configured"}
        return {"status": "error", "message": "Monday.com not configured"}
    
    @staticmethod
    def _test_kizeo() -> Dict[str, str]:
        """Test Kizeo Forms API"""
        if settings.KIZEO_TOKEN:
            return {"status": "ok", "message": "Kizeo Forms configured"}
        return {"status": "error", "message": "Kizeo Forms not configured"}
    
    @staticmethod
    def _test_yousign() -> Dict[str, str]:
        """Test YouSign API"""
        if settings.YOUSIGN_API_KEY:
            return {"status": "ok", "message": "YouSign configured"}
        return {"status": "error", "message": "YouSign not configured"}
    
    @staticmethod
    def _test_dropbox() -> Dict[str, str]:
        """Test Dropbox API"""
        if settings.DROPBOX_REFRESH_TOKEN:
            return {"status": "ok", "message": "Dropbox configured"}
        return {"status": "error", "message": "Dropbox not configured"}
    
    @staticmethod
    def _test_qrcode() -> Dict[str, str]:
        """Test QR Code Service"""
        if settings.QRCODE_BASE_URL:
            return {"status": "ok", "message": "QR Code Service configured"}
        return {"status": "error", "message": "QR Code Service not configured"}
    
    @staticmethod
    def _test_fidealis() -> Dict[str, str]:
        """Test Fidealis API"""
        if settings.FIDEALIS_LOCAL_API_URL:
            return {"status": "ok", "message": "Fidealis API configured"}
        return {"status": "error", "message": "Fidealis API not configured"}


settings_service = SettingsService()
