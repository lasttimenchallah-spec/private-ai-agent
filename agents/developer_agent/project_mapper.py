from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.policy_engine import PolicyEngine


PROJECT_MAPS_DIR = Path("/workspace/private-ai-agent/memory/project_maps")
LOG_PATH = Path("/workspace/private-ai-agent/logs/project_mapper.log")


@dataclass
class ProjectMapResult:
    status: str
    root_path: str
    map_path: str | None
    reason: str
    data: dict | None = None


class ProjectMapper:
    def __init__(self) -> None:
        self.policy_engine = PolicyEngine()

    def _log(self, result: ProjectMapResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _detect_languages(self, files: list[Path]) -> list[str]:
        suffix_map = {
            ".py": "Python",
            ".js": "JavaScript",
            ".jsx": "JavaScript/React",
            ".ts": "TypeScript",
            ".tsx": "TypeScript/React",
            ".php": "PHP",
            ".java": "Java",
            ".go": "Go",
            ".rs": "Rust",
            ".rb": "Ruby",
            ".cs": "C#",
            ".cpp": "C++",
            ".c": "C",
            ".html": "HTML",
            ".css": "CSS",
            ".scss": "SCSS",
            ".sql": "SQL",
        }

        detected = set()

        for file in files:
            lang = suffix_map.get(file.suffix.lower())
            if lang:
                detected.add(lang)

        return sorted(detected)

    def _detect_package_manager(self, root: Path) -> list[str]:
        managers = []

        checks = {
            "npm": "package-lock.json",
            "pnpm": "pnpm-lock.yaml",
            "yarn": "yarn.lock",
            "pip": "requirements.txt",
            "poetry": "pyproject.toml",
            "composer": "composer.json",
            "cargo": "Cargo.toml",
            "go modules": "go.mod",
        }

        for name, file_name in checks.items():
            if (root / file_name).exists():
                managers.append(name)

        return managers

    def _detect_frameworks(self, root: Path, files: list[Path]) -> list[str]:
        frameworks = set()

        package_json = root / "package.json"
        if package_json.exists():
            try:
                data = json.loads(package_json.read_text(encoding="utf-8", errors="replace"))
                deps = {}
                deps.update(data.get("dependencies", {}))
                deps.update(data.get("devDependencies", {}))

                if "next" in deps:
                    frameworks.add("Next.js")
                if "react" in deps:
                    frameworks.add("React")
                if "vue" in deps:
                    frameworks.add("Vue")
                if "express" in deps:
                    frameworks.add("Express")
                if "nestjs" in deps or "@nestjs/core" in deps:
                    frameworks.add("NestJS")
                if "playwright" in deps or "@playwright/test" in deps:
                    frameworks.add("Playwright")
            except Exception:
                pass

        if (root / "artisan").exists():
            frameworks.add("Laravel")

        if (root / "manage.py").exists():
            frameworks.add("Django")

        for file in files:
            path_str = str(file).lower()
            if "fastapi" in path_str:
                frameworks.add("FastAPI")
            if "flask" in path_str:
                frameworks.add("Flask")

        return sorted(frameworks)

    def _relative_files(self, root: Path, files: list[Path], keywords: list[str]) -> list[str]:
        results = []

        for file in files:
            lower = str(file.relative_to(root)).lower()
            if any(k in lower for k in keywords):
                results.append(str(file.relative_to(root)))

        return sorted(results)[:100]

    def map_project(self, root_path: str, project_name: str | None = None) -> ProjectMapResult:
        path_decision = self.policy_engine.check_path(root_path)

        if path_decision.status != "allowed":
            result = ProjectMapResult(
                status="blocked",
                root_path=root_path,
                map_path=None,
                reason=path_decision.reason,
            )
            self._log(result)
            return result

        root = Path(root_path).resolve()

        if not root.exists():
            result = ProjectMapResult(
                status="error",
                root_path=str(root),
                map_path=None,
                reason="Project root does not exist.",
            )
            self._log(result)
            return result

        ignored_dirs = {
            ".git",
            ".venv",
            "venv",
            "node_modules",
            "__pycache__",
            "dist",
            "build",
            ".next",
            "vendor",
            "coverage",
        }

        all_files: list[Path] = []

        for file in root.rglob("*"):
            if not file.is_file():
                continue

            parts = set(file.parts)
            if parts.intersection(ignored_dirs):
                continue

            all_files.append(file)

        name = project_name or root.name

        config_files = self._relative_files(
            root,
            all_files,
            [
                "package.json",
                "requirements.txt",
                "pyproject.toml",
                "dockerfile",
                "docker-compose",
                ".env.example",
                "config",
                "settings",
            ],
        )

        route_files = self._relative_files(
            root,
            all_files,
            [
                "route",
                "routes",
                "controller",
                "controllers",
                "api",
                "endpoint",
                "views",
                "pages",
                "app/",
            ],
        )

        test_files = self._relative_files(
            root,
            all_files,
            [
                "test",
                "tests",
                "spec",
                "__tests__",
            ],
        )

        security_files = self._relative_files(
            root,
            all_files,
            [
                "auth",
                "session",
                "csrf",
                "captcha",
                "turnstile",
                "cloudflare",
                "rate",
                "permission",
                "middleware",
                "security",
                "jwt",
            ],
        )

        data = {
            "project": {
                "name": name,
                "root_path": str(root),
                "mapped_at": datetime.now(timezone.utc).isoformat(),
            },
            "summary": {
                "total_files_indexed": len(all_files),
                "languages": self._detect_languages(all_files),
                "frameworks": self._detect_frameworks(root, all_files),
                "package_managers": self._detect_package_manager(root),
            },
            "important_files": {
                "config_files": config_files,
                "route_files": route_files,
                "test_files": test_files,
                "security_files": security_files,
            },
        }

        PROJECT_MAPS_DIR.mkdir(parents=True, exist_ok=True)
        map_path = PROJECT_MAPS_DIR / f"{name}_project_map.json"
        map_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        result = ProjectMapResult(
            status="success",
            root_path=str(root),
            map_path=str(map_path),
            reason="Project mapped successfully.",
            data=data,
        )

        self._log(result)
        return result


if __name__ == "__main__":
    mapper = ProjectMapper()

    result = mapper.map_project(
        root_path="/workspace/private-ai-agent",
        project_name="private-ai-agent",
    )

    print("STATUS:", result.status)
    print("REASON:", result.reason)
    print("MAP PATH:", result.map_path)

    if result.data:
        print("SUMMARY:")
        print(json.dumps(result.data["summary"], indent=2, ensure_ascii=False))
        print("IMPORTANT FILES:")
        print(json.dumps(result.data["important_files"], indent=2, ensure_ascii=False)[:2000])
