"""Small, local and atomic JSON persistence for user profiles."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
DEFAULT_SETTINGS: dict[str, Any] = {
    "color_theme": "vintage_sunset",
    "instrument_style": "acoustic",
    "fret_spacing": "realistic",
    "neck_width": "realistic",
    "audio_enabled": True,
    "choice_layout": "compact",
}

ADAPTIVE_SOURCE_MODES = {
    "找位置",
    "认音",
    "认音程",
    "音阶定位",
    "和弦内音",
    "琶音路径",
}

ADAPTIVE_SPEED_BASELINES_MS = {
    "找位置": 6_000,
    "认音": 5_000,
    "认音程": 8_000,
    "音阶定位": 8_000,
    "和弦内音": 8_000,
    "琶音路径": 15_000,
}


def build_adaptive_review_candidates(
    attempts: list[dict[str, Any]],
    source_mode: str | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Aggregate compatible attempts into weighted review targets.

    Recent accuracy and repeated errors carry the most weight. Slow answers
    and targets not seen recently add smaller review pressure. The latest
    attempt in each group supplies the configuration metadata used to rebuild
    a fresh question instead of replaying the exact old position.
    """
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for attempt in attempts:
        metadata = attempt.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        mode = str(metadata.get("adaptive_source_mode") or attempt.get("mode") or "")
        subtype = str(metadata.get("adaptive_source_subtype") or attempt.get("subtype") or "")
        if mode not in ADAPTIVE_SOURCE_MODES or (source_mode is not None and mode != source_mode):
            continue
        target = str(attempt.get("target_label") or attempt.get("answer_label") or "未分类")
        groups.setdefault((mode, subtype, target), []).append(attempt)

    now_value = now or datetime.now(timezone.utc)
    if now_value.tzinfo is None:
        now_value = now_value.replace(tzinfo=timezone.utc)
    candidates: list[dict[str, Any]] = []
    for (mode, subtype, target), history in groups.items():
        recent = history[-8:]
        recency_weights = [0.72 ** (len(recent) - index - 1) for index in range(len(recent))]
        weight_total = sum(recency_weights) or 1.0
        mistake_risk = sum(
            weight * (0.0 if item.get("first_try_correct") else 1.0)
            for weight, item in zip(recency_weights, recent)
        ) / weight_total
        repeated_error_risk = sum(
            weight * min(int(item.get("wrong_count", 0)) / 2, 1.0)
            for weight, item in zip(recency_weights, recent)
        ) / weight_total
        speed_baseline = ADAPTIVE_SPEED_BASELINES_MS[mode]
        speed_risk = sum(
            weight * min(max(int(item.get("response_ms", 0)), 0) / speed_baseline, 1.0)
            for weight, item in zip(recency_weights, recent)
        ) / weight_total

        last_seen = recent[-1].get("completed_at")
        try:
            last_seen_at = datetime.fromisoformat(str(last_seen))
            if last_seen_at.tzinfo is None:
                last_seen_at = last_seen_at.replace(tzinfo=timezone.utc)
            days_since = max((now_value - last_seen_at).total_seconds() / 86_400, 0.0)
        except (TypeError, ValueError):
            days_since = 0.0
        due_risk = min(days_since / 21, 1.0)
        risk = (
            mistake_risk * 0.48
            + repeated_error_risk * 0.20
            + speed_risk * 0.22
            + due_risk * 0.10
        )
        reasons = {
            "首答失误偏高": mistake_risk,
            "重复错误偏多": repeated_error_risk,
            "反应时间偏慢": speed_risk,
            "距离上次练习较久": due_risk,
        }
        reason = max(reasons, key=reasons.get)
        if reasons[reason] < 0.20:
            reason = "保持熟练度"
        candidates.append(
            {
                "key": f"{mode}|{subtype}|{target}",
                "source_mode": mode,
                "source_subtype": subtype,
                "target_label": target,
                "risk": risk,
                "weight": 0.35 + risk * 4 + min(len(history) / 20, 0.5),
                "reason": reason,
                "questions": len(history),
                "attempt": dict(history[-1]),
            }
        )
    return sorted(candidates, key=lambda item: (item["risk"], item["questions"]), reverse=True)


def default_data_path() -> Path:
    overridden = os.environ.get("FRETBOARD_TRAINER_DATA")
    if overridden:
        return Path(overridden).expanduser()
    base = Path(os.environ.get("APPDATA", Path.home()))
    return base / "FretboardTrainer" / "profiles.json"


def validate_username(username: str) -> str:
    cleaned = username.strip()
    if not 1 <= len(cleaned) <= 24:
        raise ValueError("用户名需为 1–24 个字符")
    if any(ord(character) < 32 for character in cleaned):
        raise ValueError("用户名不能包含控制字符")
    return cleaned


class ProfileStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_data_path()
        self.data = self._load()

    def _empty(self) -> dict[str, Any]:
        return {"schema_version": SCHEMA_VERSION, "active_user": "", "users": {}}

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._empty()
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict) or not isinstance(loaded.get("users"), dict):
                raise ValueError("invalid profile structure")
            loaded.setdefault("schema_version", SCHEMA_VERSION)
            loaded.setdefault("active_user", "")
            return loaded
        except (OSError, json.JSONDecodeError, ValueError):
            # Preserve a broken file for manual recovery and let the app start.
            try:
                backup = self.path.with_suffix(".broken.json")
                if not backup.exists():
                    backup.write_bytes(self.path.read_bytes())
            except OSError:
                pass
            return self._empty()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(self.path)

    @property
    def active_user(self) -> str:
        value = self.data.get("active_user", "")
        return value if value in self.data["users"] else ""

    def ensure_user(self, username: str) -> str:
        username = validate_username(username)
        users = self.data["users"]
        if username not in users:
            users[username] = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "attempts": [],
                "settings": dict(DEFAULT_SETTINGS),
            }
        self.data["active_user"] = username
        self.save()
        return username

    def add_attempt(self, username: str, attempt: dict[str, Any]) -> None:
        if username not in self.data["users"]:
            raise KeyError("unknown user")
        record = dict(attempt)
        record.setdefault("completed_at", datetime.now(timezone.utc).isoformat())
        attempts = self.data["users"][username].setdefault("attempts", [])
        attempts.append(record)
        # Keep the local file bounded while retaining ample history.
        if len(attempts) > 20_000:
            del attempts[:-20_000]
        self.save()

    def attempts(self, username: str, since: datetime | None = None) -> list[dict[str, Any]]:
        user = self.data["users"].get(username, {})
        attempts = list(user.get("attempts", []))
        if since is None:
            return attempts
        since_value = since if since.tzinfo is not None else since.replace(tzinfo=timezone.utc)
        filtered: list[dict[str, Any]] = []
        for attempt in attempts:
            try:
                completed = datetime.fromisoformat(str(attempt.get("completed_at")))
                if completed.tzinfo is None:
                    completed = completed.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                continue
            if completed >= since_value:
                filtered.append(attempt)
        return filtered

    def settings(self, username: str) -> dict[str, Any]:
        user = self.data["users"].get(username, {})
        stored = user.get("settings", {})
        return {**DEFAULT_SETTINGS, **stored}

    def update_settings(self, username: str, updates: dict[str, Any]) -> dict[str, Any]:
        if username not in self.data["users"]:
            raise KeyError("unknown user")
        accepted = {key: value for key, value in updates.items() if key in DEFAULT_SETTINGS}
        self.data["users"][username].setdefault("settings", {}).update(accepted)
        self.save()
        return self.settings(username)

    def adaptive_review_candidates(
        self,
        username: str,
        source_mode: str | None = None,
    ) -> list[dict[str, Any]]:
        return build_adaptive_review_candidates(self.attempts(username), source_mode)

    def summary(
        self,
        username: str,
        mode: str | None = None,
        since: datetime | None = None,
        activity_days: int = 7,
    ) -> dict[str, Any]:
        all_attempts = self.attempts(username, since)
        attempts = [item for item in all_attempts if item.get("mode") == mode] if mode else all_attempts
        total = len(attempts)
        first_try = sum(bool(item.get("first_try_correct")) for item in attempts)
        wrong_total = sum(int(item.get("wrong_count", 0)) for item in attempts)
        response_values = [int(item.get("response_ms", 0)) for item in attempts if item.get("response_ms") is not None]
        target_stats: dict[str, dict[str, float | int]] = {}
        for item in attempts:
            target = str(item.get("target_label") or item.get("answer_label") or "未分类")
            stats = target_stats.setdefault(
                target,
                {"questions": 0, "wrong": 0, "first_try": 0, "response_total_ms": 0},
            )
            stats["questions"] += 1
            stats["wrong"] += int(item.get("wrong_count", 0))
            stats["first_try"] += int(bool(item.get("first_try_correct")))
            stats["response_total_ms"] += int(item.get("response_ms", 0))
        for stats in target_stats.values():
            questions = int(stats["questions"])
            stats["first_try_rate"] = float(stats["first_try"]) / questions * 100
            stats["average_ms"] = float(stats["response_total_ms"]) / questions
            accuracy_risk = 1 - float(stats["first_try"]) / questions
            repeated_error_risk = min(float(stats["wrong"]) / questions, 1.0)
            speed_risk = min(float(stats["average_ms"]) / 10_000, 1.0)
            stats["risk"] = accuracy_risk * 0.55 + repeated_error_risk * 0.2 + speed_risk * 0.25
        weak_targets = sorted(
            target_stats.items(),
            key=lambda pair: (pair[1]["wrong"], pair[1]["questions"]),
            reverse=True,
        )
        target_heatmap = sorted(
            target_stats.items(),
            key=lambda pair: (pair[1]["risk"], pair[1]["questions"]),
            reverse=True,
        )
        mode_stats: dict[str, dict[str, float | int]] = {}
        for item in attempts:
            mode = str(item.get("mode") or "未分类")
            stats = mode_stats.setdefault(mode, {"questions": 0, "first_try": 0, "wrong": 0, "response_total_ms": 0})
            stats["questions"] += 1
            stats["first_try"] += int(bool(item.get("first_try_correct")))
            stats["wrong"] += int(item.get("wrong_count", 0))
            stats["response_total_ms"] += int(item.get("response_ms", 0))
        today = datetime.now().astimezone().date()
        activity_days = min(max(activity_days, 1), 30)
        activity_map = {today - timedelta(days=offset): 0 for offset in range(activity_days - 1, -1, -1)}
        for item in attempts:
            try:
                completed = datetime.fromisoformat(str(item.get("completed_at"))).astimezone().date()
            except (TypeError, ValueError):
                continue
            if completed in activity_map:
                activity_map[completed] += 1
        return {
            "total": total,
            "first_try_rate": (first_try / total * 100) if total else 0.0,
            "average_ms": (sum(response_values) / len(response_values)) if response_values else 0.0,
            "wrong_total": wrong_total,
            "weak_targets": weak_targets[:5],
            "target_heatmap": target_heatmap[:12],
            "target_metrics": list(target_stats.items()),
            "mode_stats": mode_stats,
            "activity": [(day.isoformat(), count) for day, count in activity_map.items()],
            # Kept for profile/report integrations written before time filtering.
            "activity_7d": [(day.isoformat(), count) for day, count in activity_map.items()],
        }
