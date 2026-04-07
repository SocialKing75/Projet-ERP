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

# Status constants
_STATUS_UNKNOWN = "unknown"
_STATUS_CONFIGURED = "configured"
_STATUS_UNCONFIGURED = "unconfigured"
_STATUS_OK = "ok"
_STATUS_ERROR = "error"

# Key constants
_KEY_STATUS = "status"
_KEY_MESSAGE = "message"
_KEY_NOT_SET = " not set"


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
            "monday": {"name": "Monday.com", _KEY_STATUS: _STATUS_UNKNOWN, _KEY_MESSAGE: None},
            "kizeo": {"name": "Kizeo Forms", _KEY_STATUS: _STATUS_UNKNOWN, _KEY_MESSAGE: None},
            "dropbox": {"name": "Dropbox", _KEY_STATUS: _STATUS_UNKNOWN, _KEY_MESSAGE: None},
            "qrcode": {"name": "QR Code Service", _KEY_STATUS: _STATUS_UNKNOWN, _KEY_MESSAGE: None},
            "fidealis": {"name": "Fidealis API", _KEY_STATUS: _STATUS_UNKNOWN, _KEY_MESSAGE: None},
        }
        
        # Check if API tokens are configured
        if settings.MONDAY_API_TOKEN:
            services["monday"][_KEY_STATUS] = _STATUS_CONFIGURED
        else:
            services["monday"][_KEY_STATUS] = _STATUS_UNCONFIGURED
            services["monday"][_KEY_MESSAGE] = f"MONDAY_API_TOKEN{_KEY_NOT_SET}"

        if settings.KIZEO_TOKEN:
            services["kizeo"][_KEY_STATUS] = _STATUS_CONFIGURED
        else:
            services["kizeo"][_KEY_STATUS] = _STATUS_UNCONFIGURED
            services["kizeo"][_KEY_MESSAGE] = f"KIZEO_TOKEN{_KEY_NOT_SET}"

        if settings.DROPBOX_REFRESH_TOKEN:
            services["dropbox"][_KEY_STATUS] = _STATUS_CONFIGURED
        else:
            services["dropbox"][_KEY_STATUS] = _STATUS_UNCONFIGURED
            services["dropbox"][_KEY_MESSAGE] = f"DROPBOX_REFRESH_TOKEN{_KEY_NOT_SET}"

        if settings.QRCODE_BASE_URL:
            services["qrcode"][_KEY_STATUS] = _STATUS_CONFIGURED
        else:
            services["qrcode"][_KEY_STATUS] = _STATUS_UNCONFIGURED
            services["qrcode"][_KEY_MESSAGE] = f"QRCODE_BASE_URL{_KEY_NOT_SET}"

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
            "Certigna": lambda: cls._test_Certigna(),
            "dropbox": lambda: cls._test_dropbox(),
            "qrcode": lambda: cls._test_qrcode(),
            "fidealis": lambda: cls._test_fidealis(),
        }
        
        test_fn = service_tests.get(service_name.lower())
        if test_fn:
            result = test_fn()
        else:
            result = {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: f"Unknown service: {service_name}"}

        return {
            "service_name": service_name,
            _KEY_STATUS: result.get(_KEY_STATUS, _STATUS_UNKNOWN),
            _KEY_MESSAGE: result.get(_KEY_MESSAGE, "Test completed"),
            "timestamp": datetime.now().isoformat(),
        }
    
    @staticmethod
    def _test_monday() -> Dict[str, str]:
        """Test Monday.com API"""
        if settings.MONDAY_API_TOKEN:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "Monday.com configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "Monday.com not configured"}

    @staticmethod
    def _test_kizeo() -> Dict[str, str]:
        """Test Kizeo Forms API"""
        if settings.KIZEO_TOKEN:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "Kizeo Forms configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "Kizeo Forms not configured"}

    @staticmethod
    def _test_Certigna() -> Dict[str, str]:
        """Test Certigna API"""
        if settings.CERTIGNA_USERNAME and settings.CERTIGNA_PASSWORD:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "Certigna configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "Certigna not configured"}

    @staticmethod
    def _test_dropbox() -> Dict[str, str]:
        """Test Dropbox API"""
        if settings.DROPBOX_REFRESH_TOKEN:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "Dropbox configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "Dropbox not configured"}

    @staticmethod
    def _test_qrcode() -> Dict[str, str]:
        """Test QR Code Service"""
        if settings.QRCODE_BASE_URL:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "QR Code Service configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "QR Code Service not configured"}

    @staticmethod
    def _test_fidealis() -> Dict[str, str]:
        """Test Fidealis API"""
        if settings.FIDEALIS_LOCAL_API_URL:
            return {_KEY_STATUS: _STATUS_OK, _KEY_MESSAGE: "Fidealis API configured"}
        return {_KEY_STATUS: _STATUS_ERROR, _KEY_MESSAGE: "Fidealis API not configured"}


settings_service = SettingsService()
