"""Сервисы админ-панели FrankPhoto: реальные серверные метрики, тестовые загрузки, тестовые боты и безопасный нагрузочный тест."""

from __future__ import annotations

import asyncio
import io
import logging
import random
import struct
import time
import zlib
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from aiogram import Bot

from bot.services.storage import TelegramChannelStorage, UserProfile

logger = logging.getLogger(__name__)

TEST_USER_ID_BASE = 9_000_000_000_000_000  # 16-значный диапазон, не пересекается с реальными Telegram ID


def _make_valid_png_bytes(width: int = 128, height: int = 128, rgb: tuple[int, int, int] = (99, 102, 241)) -> bytes:
    """Генерирует валидный PNG-файл заданного размера без внешних зависимостей."""
    r, g, b = rgb
    raw_row = b"\x00" + bytes([r, g, b]) * width
    raw = raw_row * height
    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw, 6)) + _chunk(b"IEND", b"")


def _make_valid_jpeg_bytes(size_kb: int = 24) -> bytes:
    """Генерирует минимально валидный JPEG с заданным размером для теста загрузки."""
    header = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xfe"
    pad_len = max(64, size_kb * 1024 - len(header) - 4)
    com_len = min(65000, pad_len)
    payload = header + struct.pack("!H", com_len + 2) + (b"F" * com_len) + b"\xff\xd9"
    return payload


def _make_valid_mp4_bytes(size_kb: int = 64) -> bytes:
    """Генерирует валидный MP4-контейнер (ftyp + mdat) для теста видеозагрузки."""
    ftyp = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
    body_len = max(512, size_kb * 1024 - len(ftyp) - 8)
    mdat = struct.pack("!I", body_len + 8) + b"mdat" + (b"\x00" * body_len)
    return ftyp + mdat


class ServerMetrics:
    """Реальный сборщик метрик HTTP-запросов, времени ответа, ошибок, загрузок и онлайн-активности."""

    def __init__(self) -> None:
        self.started_at: float = time.time()
        self.total_requests: int = 0
        self.failed_requests: int = 0
        self.server_errors: int = 0
        self.upload_attempts: int = 0
        self.upload_success: int = 0
        self.upload_failed: int = 0
        self._latencies_ms: deque[float] = deque(maxlen=500)
        self._online_real_users: dict[int, float] = {}
        self._recent_errors: deque[str] = deque(maxlen=20)

    def record_request(self, status_code: int, duration_ms: float, *, path: str = "", user_id: int | None = None, is_test: bool = False) -> None:
        self.total_requests += 1
        self._latencies_ms.append(max(0.0, float(duration_ms)))
        if status_code >= 500:
            self.server_errors += 1
            self.failed_requests += 1
            self._recent_errors.append(f"{status_code} {path[:40]}")
        elif status_code >= 400:
            self.failed_requests += 1
        if user_id and user_id > 0 and not is_test and user_id < TEST_USER_ID_BASE:
            self._online_real_users[int(user_id)] = time.time()

    def record_upload(self, success: bool) -> None:
        self.upload_attempts += 1
        if success:
            self.upload_success += 1
        else:
            self.upload_failed += 1

    def online_count(self, window_sec: int = 300) -> int:
        cutoff = time.time() - window_sec
        stale = [uid for uid, ts in self._online_real_users.items() if ts < cutoff]
        for uid in stale:
            self._online_real_users.pop(uid, None)
        return len(self._online_real_users)

    def avg_response_ms(self) -> float:
        if not self._latencies_ms:
            return 0.0
        return round(sum(self._latencies_ms) / len(self._latencies_ms), 1)

    def error_rate(self) -> float:
        if self.total_requests <= 0:
            return 0.0
        return self.server_errors / self.total_requests

    def snapshot(self) -> dict[str, Any]:
        return {
            "uptime_sec": int(max(0, time.time() - self.started_at)),
            "total_requests": self.total_requests,
            "failed_requests": self.failed_requests,
            "server_errors": self.server_errors,
            "upload_attempts": self.upload_attempts,
            "upload_success": self.upload_success,
            "upload_failed": self.upload_failed,
            "avg_response_ms": self.avg_response_ms(),
            "online_users": self.online_count(300),
            "recent_errors": list(self._recent_errors)[-5:],
        }


@dataclass
class UploadTestCaseResult:
    name: str
    ok: bool
    duration_ms: float
    size_bytes: int
    speed_kbps: float
    detail: str = ""


class AdminTestUploadRunner:
    """Безопасный запуск тестовых загрузок фото, видео и параллельных пакетов с автоочисткой."""

    def __init__(self, metrics: ServerMetrics) -> None:
        self.metrics = metrics
        self.last_report: dict[str, Any] | None = None
        self.running: bool = False

    async def run_suite(
        self,
        bot: Bot,
        storage: TelegramChannelStorage,
        mode: str = "all",
        *,
        auto_cleanup: bool = True,
    ) -> dict[str, Any]:
        if self.running:
            return {"ok": False, "error": "Тест загрузок уже выполняется"}
        self.running = True
        started = time.monotonic()
        results: list[UploadTestCaseResult] = []
        created_codes: list[str] = []
        tester_profile = UserProfile(
            id=TEST_USER_ID_BASE + 1,
            display_name="UploadTester",
            username="upload_tester_bot",
            bio="Служебный аккаунт для проверки загрузок",
            is_test_account=True,
        )
        try:
            await storage.upsert_profile(bot, tester_profile)

            cases: list[tuple[str, str, bytes, str]] = []
            if mode in {"photo", "all"}:
                cases.append(("Фото PNG (128×128)", "test_small.png", _make_valid_png_bytes(128, 128), "image/png"))
                cases.append(("Фото JPEG (48 КБ)", "test_med.jpg", _make_valid_jpeg_bytes(48), "image/jpeg"))
            if mode in {"video", "all"}:
                cases.append(("Видео MP4 (64 КБ)", "test_clip.mp4", _make_valid_mp4_bytes(64), "video/mp4"))
                cases.append(("Видео MP4 (256 КБ)", "test_hd.mp4", _make_valid_mp4_bytes(256), "video/mp4"))

            async def _run_one(label: str, fn: str, payload: bytes, mime: str) -> UploadTestCaseResult:
                t0 = time.monotonic()
                try:
                    rec = await storage.publish_uploaded_files(
                        bot,
                        tester_profile,
                        [(fn, payload, mime)],
                        title=f"[TEST] {label}",
                        visibility="link_only",
                    )
                    created_codes.append(rec.code)
                    fetched = await storage.get_publication_by_code(bot, rec.code)
                    if fetched is None or not fetched.items:
                        raise RuntimeError("Загруженный файл не найден в индексе")
                    dur_ms = (time.monotonic() - t0) * 1000.0
                    speed = (len(payload) / 1024.0) / max(0.001, dur_ms / 1000.0)
                    self.metrics.record_upload(True)
                    return UploadTestCaseResult(label, True, round(dur_ms, 1), len(payload), round(speed, 1), f"code={rec.code[:8]}")
                except Exception as exc:
                    dur_ms = (time.monotonic() - t0) * 1000.0
                    self.metrics.record_upload(False)
                    return UploadTestCaseResult(label, False, round(dur_ms, 1), len(payload), 0.0, str(exc)[:80])

            for label, fn, payload, mime in cases:
                results.append(await _run_one(label, fn, payload, mime))

            if mode in {"parallel", "all"}:
                # Безопасная параллельная загрузка (3 одновременных файла)
                par_tasks = [
                    _run_one(f"Параллельная #{i}", f"par_{i}.png", _make_valid_png_bytes(96, 96, (50 * i, 120, 220)), "image/png")
                    for i in range(1, 4)
                ]
                results.extend(await asyncio.gather(*par_tasks))

            cleaned = 0
            if auto_cleanup:
                for code in created_codes:
                    if await storage.admin_delete_publication(bot, code):
                        cleaned += 1

            total_ms = round((time.monotonic() - started) * 1000.0, 1)
            passed = sum(1 for r in results if r.ok)
            failed = len(results) - passed
            report = {
                "ok": failed == 0,
                "mode": mode,
                "passed": passed,
                "failed": failed,
                "total_ms": total_ms,
                "cleaned": cleaned,
                "finished_at": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
                "cases": [
                    {
                        "name": r.name,
                        "ok": r.ok,
                        "duration_ms": r.duration_ms,
                        "size_kb": round(r.size_bytes / 1024.0, 1),
                        "speed_kbps": r.speed_kbps,
                        "detail": r.detail,
                    }
                    for r in results
                ],
            }
            self.last_report = report
            return report
        finally:
            self.running = False


BOT_ROLES = [
    ("video_fan", "Артём (Видео)", "Смотрю и оцениваю короткие ролики"),
    ("photo_lover", "Алина (Фото)", "Коллекционирую эстетичные кадры и обои"),
    ("commenter", "Макс (Критик)", "Пишу отзывы и обсуждаю публикации"),
    ("creator", "Лера (Автор)", "Публикую тестовые фото и видео"),
    ("explorer", "Денис (Поиск)", "Ищу по тегам и открываю новые профили"),
]

SAMPLE_COMMENTS = [
    "Отличный кадр!",
    "Очень атмосферно вышло",
    "Крутой монтаж, плавно смотрится",
    "Сохранил себе в закладки",
    "Интересный ракурс, продолжай!",
]


@dataclass
class SimBotRecord:
    user_id: int
    display_name: str
    username: str
    role: str
    actions: int = 0
    last_action: str = "Создан"
    uploads: int = 0
    reactions: int = 0
    comments: int = 0
    views: int = 0


class TestBotSimulator:
    """Управляемый симулятор тестовых пользователей с реалистичными интервалами и безопасным нагрузочным тестом."""

    def __init__(self, metrics: ServerMetrics) -> None:
        self.metrics = metrics
        self.bots: dict[int, SimBotRecord] = {}
        self.running: bool = False
        self.intensity: str = "medium"  # low | medium | high
        self.duration_sec: int = 120
        self.load_mode: bool = False
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()
        self.last_load_report: dict[str, Any] | None = None
        self._max_concurrent_uploads = asyncio.Semaphore(2)

    async def create_bots(self, bot: Bot, storage: TelegramChannelStorage, count: int) -> list[SimBotRecord]:
        safe_count = max(1, min(20, int(count)))
        created: list[SimBotRecord] = []
        existing_max = max(self.bots.keys(), default=TEST_USER_ID_BASE + 10)
        for i in range(1, safe_count + 1):
            uid = existing_max + i
            role, base_name, bio = BOT_ROLES[(uid - 1) % len(BOT_ROLES)]
            uname = f"testbot_{uid - TEST_USER_ID_BASE}"
            name = f"{base_name} #{uid - TEST_USER_ID_BASE}"
            prof = UserProfile(
                id=uid,
                display_name=name,
                username=uname,
                bio=bio,
                is_test_account=True,
            )
            await storage.upsert_profile(bot, prof)
            rec = SimBotRecord(user_id=uid, display_name=name, username=uname, role=role)
            self.bots[uid] = rec
            created.append(rec)
        return created

    def set_intensity(self, level: str) -> str:
        if level in {"low", "medium", "high"}:
            self.intensity = level
        return self.intensity

    def set_duration(self, sec: int) -> int:
        self.duration_sec = max(15, min(600, int(sec)))
        return self.duration_sec

    async def start(
        self,
        bot: Bot,
        storage: TelegramChannelStorage,
        *,
        load_test: bool = False,
    ) -> bool:
        if self.running:
            return False
        if not self.bots:
            await self.create_bots(bot, storage, 3)
        self.running = True
        self.load_mode = load_test
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_loop(bot, storage, load_test=load_test))
        return True

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        self.running = False
        self.load_mode = False

    async def _perform_bot_step(self, bot: Bot, storage: TelegramChannelStorage, sim: SimBotRecord) -> tuple[bool, float]:
        t0 = time.monotonic()
        try:
            feed, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=sim.user_id, limit=15)
            choice = random.random()

            if sim.role == "creator" and choice < 0.25 and not self._max_concurrent_uploads.locked():
                async with self._max_concurrent_uploads:
                    prof = storage.get_cached_profile(sim.user_id) or UserProfile(
                        id=sim.user_id, display_name=sim.display_name, username=sim.username, is_test_account=True
                    )
                    is_vid = random.random() < 0.45
                    payload = _make_valid_mp4_bytes(32) if is_vid else _make_valid_png_bytes(96, 96, (random.randint(40, 220), 110, 210))
                    fn = "sim_clip.mp4" if is_vid else "sim_shot.png"
                    mime = "video/mp4" if is_vid else "image/png"
                    await storage.publish_uploaded_files(
                        bot, prof, [(fn, payload, mime)],
                        title=f"[TEST] Пост от {sim.display_name}",
                        visibility="link_only",
                    )
                    sim.uploads += 1
                    sim.last_action = f"Загрузил {'видео' if is_vid else 'фото'}"
            elif feed and choice < 0.58:
                target = random.choice(feed)
                await storage.get_publication_by_code(bot, target.code)
                await storage.record_view(bot, target.code, f"test:{sim.user_id}", source="feed", viewer_id=sim.user_id)
                sim.views += 1
                sim.last_action = f"Открыл «{target.effective_title()[:18]}»"
            elif feed and choice < 0.80:
                target = random.choice(feed)
                await storage.toggle_reaction(bot, sim.user_id, target.code, "👍", actor_name=sim.display_name)
                sim.reactions += 1
                sim.last_action = f"Поставил 👍 на «{target.effective_title()[:16]}»"
            elif feed and choice < 0.92:
                target = random.choice(feed)
                prof = storage.get_cached_profile(sim.user_id) or UserProfile(
                    id=sim.user_id, display_name=sim.display_name, username=sim.username, is_test_account=True
                )
                try:
                    await storage.add_comment(bot, prof, target.code, random.choice(SAMPLE_COMMENTS))
                    sim.comments += 1
                    sim.last_action = f"Прокомментировал «{target.effective_title()[:14]}»"
                except Exception:
                    sim.last_action = "Просмотрел комментарии"
            else:
                await storage.list_recommended_feed(bot, tab="fresh", query="test", viewer_id=sim.user_id, limit=8)
                sim.last_action = "Использовал поиск по ленте"

            sim.actions += 1
            dur_ms = (time.monotonic() - t0) * 1000.0
            self.metrics.record_request(200, dur_ms, path="/sim/action", user_id=sim.user_id, is_test=True)
            return True, dur_ms
        except Exception as exc:
            dur_ms = (time.monotonic() - t0) * 1000.0
            self.metrics.record_request(500, dur_ms, path="/sim/error", user_id=sim.user_id, is_test=True)
            sim.last_action = f"Ошибка: {str(exc)[:30]}"
            return False, dur_ms

    async def _run_loop(self, bot: Bot, storage: TelegramChannelStorage, *, load_test: bool = False) -> None:
        started = time.monotonic()
        deadline = started + self.duration_sec
        interval_map = {"low": (3.0, 5.5), "medium": (1.5, 3.0), "high": (0.6, 1.4)}
        lo, hi = interval_map.get(self.intensity, (1.5, 3.0))
        if load_test:
            lo, hi = 0.4, 1.0

        total_ops = 0
        errors = 0
        latencies: list[float] = []
        auto_stopped_reason = ""
        bot_list = list(self.bots.values())
        peak_active = 1

        try:
            while not self._stop_event.is_set() and time.monotonic() < deadline:
                elapsed = time.monotonic() - started
                # При нагрузочном тесте плавный ramp-up числа одновременно работающих ботов
                if load_test:
                    ramp_ratio = min(1.0, max(0.2, elapsed / max(10.0, self.duration_sec * 0.6)))
                    active_cnt = max(1, min(len(bot_list), int(round(len(bot_list) * ramp_ratio))))
                else:
                    active_cnt = min(len(bot_list), 2 if self.intensity == "low" else (3 if self.intensity == "medium" else 5))
                peak_active = max(peak_active, active_cnt)
                chosen = random.sample(bot_list, k=active_cnt) if active_cnt < len(bot_list) else bot_list

                step_res = await asyncio.gather(*[self._perform_bot_step(bot, storage, b) for b in chosen])
                for ok, ms in step_res:
                    total_ops += 1
                    latencies.append(ms)
                    if not ok:
                        errors += 1

                # Автостоп при критической нагрузке (задержка > 3000мс или ошибки > 20% при >= 10 операциях)
                avg_ms = sum(latencies[-20:]) / max(1, len(latencies[-20:]))
                err_rate = errors / max(1, total_ops)
                if avg_ms > 3000.0 or (total_ops >= 10 and err_rate > 0.20):
                    auto_stopped_reason = f"Автостоп: ср. задержка {avg_ms:.0f}мс, ошибок {err_rate * 100:.1f}%"
                    break

                await asyncio.sleep(random.uniform(lo, hi))
        except asyncio.CancelledError:
            raise
        finally:
            self.running = False
            self.load_mode = False
            self.last_load_report = {
                "load_test": load_test,
                "duration_sec": round(time.monotonic() - started, 1),
                "total_ops": total_ops,
                "errors": errors,
                "avg_ms": round(sum(latencies) / max(1, len(latencies)), 1),
                "max_ms": round(max(latencies, default=0.0), 1),
                "peak_active_bots": peak_active,
                "auto_stopped_reason": auto_stopped_reason,
                "finished_at": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
            }

    async def purge_all(
        self,
        bot: Bot,
        storage: TelegramChannelStorage,
        *,
        protected_ids: set[int] | None = None,
    ) -> dict[str, int]:
        await self.stop()
        removed = await storage.purge_test_accounts(bot, protected_ids=protected_ids)
        self.bots.clear()
        return removed


class AdminSuite:
    """Единый фасад для админ-панели в Telegram-боте."""

    def __init__(self) -> None:
        self.metrics = ServerMetrics()
        self.upload_runner = AdminTestUploadRunner(self.metrics)
        self.simulator = TestBotSimulator(self.metrics)
